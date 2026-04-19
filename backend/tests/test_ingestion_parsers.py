from __future__ import annotations

from app.ingestion.parsers import parse_brvm_prices_csv, parse_document_links, parse_sikafinance_prices_html


def test_parse_brvm_prices_csv() -> None:
    payload = "date,open,high,low,close,volume,value_traded\n2025-01-02,100,105,99,103,1200,123000\n"
    records = parse_brvm_prices_csv(payload, symbol="SNTS")

    assert len(records) == 1
    assert records[0].symbol == "SNTS"
    assert str(records[0].close_price) == "103"


def test_parse_sikafinance_prices_html() -> None:
    payload = """
    <table>
      <tr><td>02/01/2025</td><td>100</td><td>104</td><td>98</td><td>102</td><td>1500</td></tr>
    </table>
    """
    records = parse_sikafinance_prices_html(payload, symbol="SNTS")

    assert len(records) == 1
    assert str(records[0].high_price) == "104"


def test_parse_document_links_only_pdf() -> None:
    payload = """
    <html><body>
      <a href=\"/docs/report-2024.pdf\">Rapport annuel</a>
      <a href=\"/docs/page.html\">Page</a>
    </body></html>
    """
    docs = parse_document_links(
        payload,
        source_domain="brvm.org",
        base_url="https://www.brvm.org/emetteurs/SNTS",
        company_symbol="SNTS",
        document_type="issuer_publication",
    )

    assert len(docs) == 1
    assert docs[0].document_url.endswith("report-2024.pdf")
