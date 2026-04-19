from __future__ import annotations

from app.ingestion.web_search import build_targeted_query, extract_candidate_urls, is_allowed_url


def test_is_allowed_url_with_issuer_domain() -> None:
    assert is_allowed_url("https://www.brvm.org/fr") is True
    assert is_allowed_url("https://investor.company-ci.com/report.pdf", issuer_domains={"company-ci.com"}) is True
    assert is_allowed_url("https://example.com/report.pdf", issuer_domains={"company-ci.com"}) is False


def test_extract_candidate_urls_filters_allowlist() -> None:
    payload = """
    https://www.brvm.org/files/report.pdf
    https://example.com/ignore.pdf
    https://amf-umoa.org/publication/doc.pdf
    """
    hits = extract_candidate_urls(payload)

    urls = [hit.url for hit in hits]
    assert "https://www.brvm.org/files/report.pdf" in urls
    assert "https://amf-umoa.org/publication/doc.pdf" in urls
    assert all("example.com" not in url for url in urls)


def test_build_targeted_query_contains_domains() -> None:
    query = build_targeted_query("Sonatel", 2024, issuer_domain="sonatel.sn")
    assert "site:brvm.org" in query
    assert "site:amf-umoa.org" in query
    assert "site:sonatel.sn" in query
