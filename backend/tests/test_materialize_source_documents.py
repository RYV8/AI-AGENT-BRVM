from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "materialize_source_documents.py"
SPEC = importlib.util.spec_from_file_location("materialize_source_documents", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
materialize_source_documents = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(materialize_source_documents)


def test_flowpaper_urls_support_cie_ebook_paths() -> None:
    document_url = "https://www.cie.ci/ebook/rapport_annuel_cie_2023/docs/rapport_annuel_cie_2023_[*,2,true].pdf"

    assert materialize_source_documents._flowpaper_root_url(document_url) == "https://www.cie.ci/ebook/rapport_annuel_cie_2023/"
    assert materialize_source_documents._flowpaper_viewer_url(document_url) == "https://www.cie.ci/ebook/rapport_annuel_cie_2023/index.php?page=1"


def test_flowpaper_urls_support_sodeci_publications_paths() -> None:
    document_url = "https://www.sodeci.ci/publications/rapport_de_gestion_2023/docs/SODECI_RAPPORT_DE_GESTION_2023_[*,2,true].pdf"

    assert materialize_source_documents._flowpaper_root_url(document_url) == "https://www.sodeci.ci/publications/rapport_de_gestion_2023/"
    assert materialize_source_documents._flowpaper_viewer_url(document_url) == "https://www.sodeci.ci/publications/rapport_de_gestion_2023/index.php?page=1"


def test_flowpaper_urls_reject_unknown_hosts() -> None:
    document_url = "https://example.com/publications/rapport/docs/file.pdf"

    assert materialize_source_documents._flowpaper_root_url(document_url) is None
    assert materialize_source_documents._flowpaper_viewer_url(document_url) is None


def test_slugify_truncates_long_titles_for_file_names() -> None:
    slug = materialize_source_documents._slugify(
        "SAPH CI : Rapport des CAC sur l'existence et la tenue conforme du registre des titres nominatifs émis par la société établi en application de l'article 746-2 de l'acte uniforme de l'OHADA relatif au droit des sociétés commerciales et GIE",
        max_length=80,
    )

    assert len(slug) <= 80
    assert slug.startswith('saph-ci-rapport-des-cac-sur-l-existence-et-la-tenue-conforme-du-registre')


def test_is_legacy_materialization_path_detects_repo_prefix() -> None:
    assert materialize_source_documents._is_legacy_materialization_path('/repo/storage/raw/file.pdf')
    assert not materialize_source_documents._is_legacy_materialization_path('/tmp/file.pdf')
    assert not materialize_source_documents._is_legacy_materialization_path(None)


def test_ensure_text_sidecar_can_skip_generation(tmp_path: Path) -> None:
    pdf_path = tmp_path / 'report.pdf'
    pdf_path.write_bytes(b'%PDF-1.4')

    assert materialize_source_documents._ensure_text_sidecar(pdf_path, mode='none') == (None, False)


def test_download_document_propagates_retry_settings(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, list[str]] = {}

    def fake_run(command, check=True, **kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        target_index = command.index('-o') + 1
        Path(command[target_index]).write_bytes(b'pdf')
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(materialize_source_documents.subprocess, 'run', fake_run)

    target = tmp_path / 'sample.pdf'
    result = materialize_source_documents._download_document(
        document_url='https://example.com/sample.pdf',
        target_path=target,
        timeout_seconds=11,
        retry_count=7,
        retry_delay_seconds=9,
    )

    assert result == target
    assert captured['command'][captured['command'].index('-o') + 1] == str(target.with_suffix('.pdf.part'))
    assert '--retry' in captured['command']
    assert '7' in captured['command']
    assert '--retry-delay' in captured['command']
    assert '9' in captured['command']


def test_materialize_flowpaper_text_propagates_retry_settings(tmp_path: Path, monkeypatch) -> None:
    captured: dict[str, tuple[int, int]] = {}

    def fake_extract_page(*, viewer_url: str, page_number: int, timeout_seconds: int, retry_count: int, retry_delay_seconds: int):
        captured['page'] = (retry_count, retry_delay_seconds)
        return '', None

    def fake_extract_json_pages(*, document_url: str, timeout_seconds: int, retry_count: int, retry_delay_seconds: int):
        captured['json'] = (retry_count, retry_delay_seconds)
        return ['page one', 'page two']

    monkeypatch.setattr(materialize_source_documents, '_extract_flowpaper_page', fake_extract_page)
    monkeypatch.setattr(materialize_source_documents, '_extract_flowpaper_json_pages', fake_extract_json_pages)

    target = tmp_path / 'sample.txt'
    result = materialize_source_documents._materialize_flowpaper_text(
        document_url='https://www.cie.ci/example/docs/sample.pdf',
        target_path=target,
        timeout_seconds=11,
        retry_count=7,
        retry_delay_seconds=9,
    )

    assert result == target
    assert captured['page'] == (7, 9)
    assert captured['json'] == (7, 9)
    assert target.read_text(encoding='utf-8') == 'page onepage two'


def test_download_document_upgrades_http_to_https_on_connect_failure(tmp_path: Path, monkeypatch) -> None:
    seen_urls: list[str] = []

    def fake_run(command, check=True, **kwargs):  # noqa: ANN001
        url = command[-1]
        seen_urls.append(url)
        if url.startswith('http://'):
            raise subprocess.CalledProcessError(7, command)
        target_index = command.index('-o') + 1
        Path(command[target_index]).write_bytes(b'pdf')
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(materialize_source_documents.subprocess, 'run', fake_run)

    target = tmp_path / 'sample.pdf'
    result = materialize_source_documents._download_document(
        document_url='http://nsiabanque.ci/wp-content/uploads/2019/09/RAPPORT-ANNUEL-2015-NSIA-BANQUE.pdf',
        target_path=target,
        timeout_seconds=11,
        retry_count=2,
        retry_delay_seconds=1,
    )

    assert result == target
    assert seen_urls[0].startswith('http://')
    assert seen_urls[-1].startswith('https://')
    assert target.exists()


def test_download_document_falls_back_to_www_alias_for_nsiabanque(tmp_path: Path, monkeypatch) -> None:
    seen_urls: list[str] = []

    def fake_run(command, check=True, **kwargs):  # noqa: ANN001
        url = command[-1]
        seen_urls.append(url)
        if url.startswith('http://') or url.startswith('https://nsiabanque.ci'):
            raise subprocess.CalledProcessError(7, command)
        target_index = command.index('-o') + 1
        Path(command[target_index]).write_bytes(b'pdf')
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(materialize_source_documents.subprocess, 'run', fake_run)

    target = tmp_path / 'sample.pdf'
    result = materialize_source_documents._download_document(
        document_url='http://nsiabanque.ci/wp-content/uploads/2020/08/RAPPORT-ANNUEL-NSIA-BANQUE-2019-vweb-1.pdf',
        target_path=target,
        timeout_seconds=11,
        retry_count=2,
        retry_delay_seconds=1,
    )

    assert result == target
    assert any(url.startswith('https://www.nsiabanque.ci') for url in seen_urls)
    assert target.exists()


def test_load_document_ids_supports_json_and_line_separated_files(tmp_path: Path) -> None:
    json_file = tmp_path / 'document_ids.json'
    json_file.write_text('["doc-1", "doc-2", ""]', encoding='utf-8')

    text_file = tmp_path / 'document_ids.txt'
    text_file.write_text('doc-3\n\n doc-4 \n', encoding='utf-8')

    assert materialize_source_documents._load_document_ids(str(json_file)) == ['doc-1', 'doc-2']
    assert materialize_source_documents._load_document_ids(str(text_file)) == ['doc-3', 'doc-4']


def test_resolve_existing_materialized_artifact_finds_existing_ciec_artifact() -> None:
    resolved = materialize_source_documents._resolve_existing_materialized_artifact(
        document={
            'document_url': 'https://www.cie.ci/ebook/pept-2018/docs/pept.pdf?reload=1546535451723',
            'discovered_from_url': 'https://www.cie.ci/ebook/pept-2018/',
            'title': 'pept.pdf?reload=1546535451723',
            'company_symbol': 'CIEC',
            'document_date': None,
        }
    )

    assert resolved is not None
    assert '/www-cie-ci/ciec/2018/' in resolved.as_posix()
    assert resolved.name.endswith('.pdf')


def test_resolve_existing_materialized_artifact_refuses_cross_company_false_positive() -> None:
    resolved = materialize_source_documents._resolve_existing_materialized_artifact(
        document={
            'document_url': 'https://www.richbourse.com/common/actualite/afficher-fichier/09-05-2025-safca-communique-franchissement-de-seuil-par-alios-finance-sa',
            'discovered_from_url': 'https://www.richbourse.com/common/actualite/index/SAFC',
            'title': 'SAFCA : Communiqué - Franchissement de seuil par ALIOS FINANCE SA',
            'company_symbol': 'SAFC',
            'document_date': None,
        }
    )

    assert resolved is None


def test_resolve_existing_materialized_artifact_requires_file_like_source_signal() -> None:
    resolved = materialize_source_documents._resolve_existing_materialized_artifact(
        document={
            'document_url': 'https://www.richbourse.com/common/actualite/index/SAFC',
            'discovered_from_url': 'https://www.richbourse.com/common/actualite/index/SAFC',
            'title': 'SAFCA : Communiqué - Franchissement de seuil par ALIOS FINANCE SA',
            'company_symbol': 'SAFC',
            'document_date': None,
        }
    )

    assert resolved is None
