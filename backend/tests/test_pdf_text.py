from __future__ import annotations

from pathlib import Path

from app.ingestion import pdf_text


def test_extract_pdf_text_uses_ocr_when_pdftotext_returns_empty(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    monkeypatch.setattr(pdf_text, "_extract_text_with_pdftotext", lambda path: "")
    monkeypatch.setattr(
        pdf_text,
        "_ocr_pdf_pages",
        lambda path, page_numbers=None: ({1: "Premiere page OCR", 2: "Deuxieme page OCR"}, 2),
    )

    result = pdf_text.extract_pdf_text(pdf_path)

    assert result.used_ocr is True
    assert result.source == "ocr"
    assert result.page_texts == ["Premiere page OCR", "Deuxieme page OCR"]
    assert result.normalized_text == "Premiere page OCR\n\nDeuxieme page OCR"


def test_extract_pdf_text_replaces_blank_pages_with_ocr(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "mixed.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    intro = "Intro page with enough text to stay layout " * 4
    conclusion = "Conclusion page with enough text to stay layout " * 4
    monkeypatch.setattr(pdf_text, "_extract_text_with_pdftotext", lambda path: f"{intro}{conclusion}")

    def fake_ocr(path: Path, page_numbers: list[int] | None = None):
        assert page_numbers == [2]
        return ({2: "Corps OCR"}, 3)

    monkeypatch.setattr(pdf_text, "_ocr_pdf_pages", fake_ocr)

    result = pdf_text.extract_pdf_text(pdf_path)

    assert result.used_ocr is True
    assert result.source == "mixed"
    assert result.page_texts == [intro.strip(), "Corps OCR", conclusion.strip()]



def test_extract_pdf_text_uses_ocr_when_layout_text_is_sparse(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / "sparse.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")

    monkeypatch.setattr(pdf_text, "_extract_text_with_pdftotext", lambda path: "a b c")
    monkeypatch.setattr(
        pdf_text,
        "_ocr_pdf_pages",
        lambda path, page_numbers=None: ({1: "Texte OCR complet"}, 1),
    )

    result = pdf_text.extract_pdf_text(pdf_path)

    assert result.used_ocr is True
    assert result.source == "ocr"
    assert result.page_texts == ["Texte OCR complet"]
