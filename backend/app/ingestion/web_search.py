from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

TRUSTED_SEARCH_DOMAINS = {
    "brvm.org",
    "amf-umoa.org",
    "bceao.int",
}


def _normalize_domain(domain: str) -> str:
    normalized = domain.lower().strip()
    if normalized.startswith("www."):
        normalized = normalized[4:]
    return normalized


def is_allowed_url(url: str, issuer_domains: set[str] | None = None) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False

    domain = _normalize_domain(parsed.netloc)
    allowed = set(TRUSTED_SEARCH_DOMAINS)
    if issuer_domains:
        allowed.update(_normalize_domain(item) for item in issuer_domains)

    return any(domain == candidate or domain.endswith(f".{candidate}") for candidate in allowed)


def build_targeted_query(company_name: str, year: int, issuer_domain: str | None = None) -> str:
    clauses = [
        f'"{company_name}"',
        str(year),
        "(rapport OR communique OR resultat OR etats financiers)",
        "(site:brvm.org OR site:amf-umoa.org)",
    ]
    if issuer_domain:
        clauses.append(f"site:{issuer_domain}")
    return " ".join(clauses)


@dataclass(frozen=True)
class SearchHit:
    url: str
    title: str


def extract_candidate_urls(text_payload: str, issuer_domains: set[str] | None = None) -> list[SearchHit]:
    pattern = re.compile(r"https?://[^\s\"'<>]+", flags=re.IGNORECASE)
    seen: set[str] = set()
    hits: list[SearchHit] = []

    for url in pattern.findall(text_payload):
        cleaned = url.rstrip(".,);]")
        if cleaned in seen:
            continue
        seen.add(cleaned)

        if is_allowed_url(cleaned, issuer_domains=issuer_domains):
            hits.append(SearchHit(url=cleaned, title=cleaned))

    return hits
