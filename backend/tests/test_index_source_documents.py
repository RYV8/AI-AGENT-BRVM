from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'index_source_documents.py'
SPEC = importlib.util.spec_from_file_location('index_source_documents', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
index_source_documents = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(index_source_documents)


def test_resolve_text_path_prefers_layout_sidecar_when_multiple_text_files_exist(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    fallback_txt = tmp_path / 'report.txt'
    fallback_txt.write_text('short fallback text that should be ignored because it is not a sibling sidecar and remains unrelated to the report pdf', encoding='utf-8')

    layout_txt = tmp_path / 'report_layout.txt'
    layout_txt.write_text(('preferred layout text with enough tokens to be treated as real extracted content ' * 4).strip(), encoding='utf-8')

    other_txt = tmp_path / 'notes.txt'
    other_txt.write_text('other file', encoding='utf-8')

    assert index_source_documents._resolve_text_path(pdf_path) == layout_txt


def test_resolve_text_path_prefers_ocr_sidecar_after_layout_sidecar(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    layout_txt = tmp_path / 'report_layout.txt'
    layout_txt.write_text(('preferred layout text with enough tokens to be treated as real extracted content ' * 4).strip(), encoding='utf-8')

    ocr_txt = tmp_path / 'report_ocr.txt'
    ocr_txt.write_text(('ocr fallback text with enough tokens to be treated as real extracted content ' * 4).strip(), encoding='utf-8')

    assert index_source_documents._resolve_text_path(pdf_path) == layout_txt


def test_load_text_payload_uses_ocr_pdf_text(monkeypatch, tmp_path: Path) -> None:
    pdf_path = tmp_path / 'scanned.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    class FakeExtraction:
        normalized_text = 'texte ocr'
        used_ocr = True
        page_texts = ['texte ocr']

    monkeypatch.setattr(
        index_source_documents,
        'extract_pdf_text',
        lambda path, use_ocr_fallback=True: FakeExtraction(),
    )

    normalized, page_texts = index_source_documents._load_text_payload(pdf_path, text_mode='auto')

    assert normalized == 'texte ocr'
    assert page_texts == ['texte ocr']
    assert pdf_path.with_name('scanned_ocr.txt').exists()


def test_resolve_text_path_ignores_empty_sidecars(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    empty_layout = tmp_path / 'report_layout.txt'
    empty_layout.write_text('   ', encoding='utf-8')

    usable_txt = tmp_path / 'notes.txt'
    usable_txt.write_text('usable text', encoding='utf-8')

    assert index_source_documents._resolve_text_path(pdf_path) is None


def test_resolve_text_path_ignores_sparse_layout_sidecars(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    sparse_layout = tmp_path / 'report_layout.txt'
    sparse_layout.write_text('a b c', encoding='utf-8')

    assert index_source_documents._resolve_text_path(pdf_path) is None


def test_resolve_text_path_does_not_pick_unrelated_neighbor_text(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    unrelated_txt = tmp_path / 'notes.txt'
    unrelated_txt.write_text('usable text', encoding='utf-8')

    assert index_source_documents._resolve_text_path(pdf_path) is None
