from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'build_boac_dividend_notice_seed.py'
SPEC = importlib.util.spec_from_file_location('build_boac_dividend_notice_seed', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
build_boac_dividend_notice_seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_boac_dividend_notice_seed)


def test_build_boac_dividend_notice_record_extracts_publication_and_payment_dates() -> None:
    notice_text = build_boac_dividend_notice_seed.BOAC_DIVIDEND_NOTICE_TEXT_PATH.read_text(encoding='utf-8', errors='replace')
    dividend = build_boac_dividend_notice_seed.build_boac_dividend_notice_record(notice_text)

    assert dividend.company_symbol == 'BOAC'
    assert dividend.fiscal_year == 2025
    assert str(dividend.dividend_per_share) == '594.528'
    assert dividend.payment_date == date(2026, 5, 6)
    assert dividend.declaration_date == date(2026, 4, 17)
    assert dividend.source_document_date == date(2026, 4, 17)
    assert dividend.source_document_url == 'https://www.richbourse.com/common/actualite/afficher-fichier/17-04-2026-boa-cote-divoire-paiement-de-dividendes-exercice-2025'
    assert dividend.source_document_title == "BOA CÔTE D'IVOIRE : Paiement de dividendes - Exercice 2025"
    assert dividend.notes == 'BRVM notice states 594,528 FCFA net per action.'
    assert dividend.gross_amount_total is None
    assert dividend.payout_ratio is None
