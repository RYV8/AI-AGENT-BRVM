from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import re
import subprocess
import tempfile
from pathlib import Path

from app.core.logging import get_logger


logger = get_logger(__name__)

PAGE_BREAK = "\f"
PAGE_COUNT_PATTERN = re.compile(r"^Pages:\s+(\d+)\s*$", re.MULTILINE)
MIN_LAYOUT_TEXT_CHARS = 200


@dataclass(frozen=True)
class PdfTextExtraction:
    page_texts: list[str]
    used_ocr: bool
    source: str

    @property
    def normalized_text(self) -> str:
        return "\n\n".join(page.strip() for page in self.page_texts if page.strip()).strip()


def _split_pages(raw_text: str) -> list[str]:
    if not raw_text:
        return [""]
    pages = [page.strip() for page in raw_text.split(PAGE_BREAK)]
    return pages or [""]


def _compact_char_count(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def is_sparse_text(text: str, *, min_chars: int = MIN_LAYOUT_TEXT_CHARS) -> bool:
    return _compact_char_count(text) < min_chars


def _extract_text_with_pdftotext(path: Path) -> str | None:
    try:
        return subprocess.run(
            ["pdftotext", "-layout", str(path), "-"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except Exception as exc:  # noqa: BLE001
        logger.debug("pdftotext_failed", path=str(path), error=str(exc))
        return None


def _pdf_page_count(path: Path) -> int | None:
    try:
        output = subprocess.run(["pdfinfo", str(path)], check=True, capture_output=True, text=True).stdout
    except Exception as exc:  # noqa: BLE001
        logger.debug("pdfinfo_failed", path=str(path), error=str(exc))
        return None

    match = PAGE_COUNT_PATTERN.search(output)
    if match is None:
        return None

    try:
        return int(match.group(1))
    except ValueError:
        return None


@lru_cache(maxsize=1)
def _load_ocr_engine():
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore
    except Exception as exc:  # noqa: BLE001
        logger.info("ocr_engine_unavailable", error=str(exc))
        return None

    try:
        return RapidOCR()
    except Exception as exc:  # noqa: BLE001
        logger.warning("ocr_engine_init_failed", error=str(exc))
        return None


def _extract_ocr_text(image_path: Path) -> str:
    engine = _load_ocr_engine()
    if engine is None:
        return ""

    try:
        result = engine(str(image_path))
    except Exception as exc:  # noqa: BLE001
        logger.debug("ocr_page_failed", image_path=str(image_path), error=str(exc))
        return ""

    if isinstance(result, tuple):
        result = result[0]

    fragments: list[str] = []
    if isinstance(result, list):
        for item in result:
            text: str | None = None
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                text = str(item[1])
            elif isinstance(item, dict):
                candidate = item.get("text") or item.get("transcription") or item.get("label")
                if candidate is not None:
                    text = str(candidate)

            if text and text.strip():
                fragments.append(text.strip())
    elif isinstance(result, str) and result.strip():
        fragments.append(result.strip())

    return re.sub(r"\s+", " ", " ".join(fragments)).strip()


def _ocr_pdf_pages(path: Path, page_numbers: list[int] | None = None) -> tuple[dict[int, str], int | None]:
    engine = _load_ocr_engine()
    if engine is None:
        return {}, None

    page_count = _pdf_page_count(path)
    if page_count is None:
        return {}, None

    selected_pages = sorted({page for page in (page_numbers or list(range(1, page_count + 1))) if 1 <= page <= page_count})
    if not selected_pages:
        return {}, page_count

    extracted: dict[int, str] = {}
    with tempfile.TemporaryDirectory(prefix="brvm-ocr-") as tmpdir:
        tmpdir_path = Path(tmpdir)
        for page_number in selected_pages:
            prefix = tmpdir_path / f"page-{page_number:04d}"
            try:
                subprocess.run(
                    [
                        "pdftoppm",
                        "-f",
                        str(page_number),
                        "-l",
                        str(page_number),
                        "-singlefile",
                        "-png",
                        str(path),
                        str(prefix),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("pdf_render_failed", path=str(path), page_number=page_number, error=str(exc))
                continue

            image_path = prefix.with_suffix(".png")
            if not image_path.exists():
                fallback_images = sorted(tmpdir_path.glob(f"{prefix.name}*.png"))
                if fallback_images:
                    image_path = fallback_images[0]

            if not image_path.exists():
                logger.debug("pdf_render_missing_image", path=str(path), page_number=page_number)
                continue

            extracted[page_number] = _extract_ocr_text(image_path)

    return extracted, page_count


def extract_pdf_text(path: Path, *, use_ocr_fallback: bool = True) -> PdfTextExtraction:
    raw_text = _extract_text_with_pdftotext(path)
    if raw_text is None:
        if not use_ocr_fallback:
            return PdfTextExtraction(page_texts=[], used_ocr=False, source="pdftotext_missing")

        ocr_pages, page_count = _ocr_pdf_pages(path)
        if not ocr_pages:
            return PdfTextExtraction(page_texts=[], used_ocr=False, source="empty")

        total_pages = page_count or max(ocr_pages)
        page_texts = [ocr_pages.get(page_number, "") for page_number in range(1, total_pages + 1)]
        return PdfTextExtraction(page_texts=page_texts, used_ocr=True, source="ocr")

    page_texts = _split_pages(raw_text)
    if not use_ocr_fallback:
        return PdfTextExtraction(page_texts=page_texts, used_ocr=False, source="pdftotext")

    normalized_text = "\n\n".join(page.strip() for page in page_texts if page.strip()).strip()
    if not normalized_text or is_sparse_text(normalized_text):
        ocr_pages, page_count = _ocr_pdf_pages(path)
        if ocr_pages:
            total_pages = page_count or max(ocr_pages)
            page_texts = [ocr_pages.get(page_number, "") for page_number in range(1, total_pages + 1)]
            return PdfTextExtraction(page_texts=page_texts, used_ocr=True, source="ocr")
        return PdfTextExtraction(page_texts=page_texts, used_ocr=False, source="pdftotext")

    blank_pages = [index + 1 for index, page in enumerate(page_texts) if not page.strip()]
    if blank_pages:
        ocr_pages, _ = _ocr_pdf_pages(path, blank_pages)
        if ocr_pages:
            combined = list(page_texts)
            used_ocr = False
            for page_number, ocr_text in ocr_pages.items():
                if ocr_text.strip() and 1 <= page_number <= len(combined):
                    combined[page_number - 1] = ocr_text.strip()
                    used_ocr = True
            if used_ocr:
                return PdfTextExtraction(page_texts=combined, used_ocr=True, source="mixed")

    return PdfTextExtraction(page_texts=page_texts, used_ocr=False, source="pdftotext")
