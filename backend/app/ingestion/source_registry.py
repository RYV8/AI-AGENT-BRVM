from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from typing import Any

from app.ingestion.types import SourceConfig


SOURCE_REGISTRY_VERSION = "v1.0.0"


SOURCE_CATALOG: tuple[SourceConfig, ...] = (
    SourceConfig(
        domain="brvm.org",
        display_name="BRVM Officiel",
        tier="tier1",
        source_type="exchange",
        parser_name="brvm_parser",
        priority=10,
        enabled=True,
        verify_ssl=False,
        rate_limit_per_minute=30,
        min_delay_seconds=0.8,
        max_retries=3,
        backoff_factor=1.8,
        classification="official",
        trust_score=0.98,
    ),
    SourceConfig(
        domain="emitteurs",
        display_name="Sites Emetteurs",
        tier="tier1",
        source_type="issuer_publications",
        parser_name="issuer_documents_parser",
        priority=20,
        enabled=True,
        verify_ssl=False,
        rate_limit_per_minute=20,
        min_delay_seconds=1.0,
        max_retries=2,
        backoff_factor=1.6,
        classification="official",
        trust_score=0.95,
        notes="SSL verification disabled because several issuer sites publish broken certificate chains.",
    ),
    SourceConfig(
        domain="amf-umoa.org",
        display_name="AMF UMOA",
        tier="tier1",
        source_type="regulator",
        parser_name="amf_publications_parser",
        priority=30,
        enabled=True,
        verify_ssl=False,
        rate_limit_per_minute=25,
        min_delay_seconds=1.0,
        max_retries=3,
        backoff_factor=1.8,
        classification="official",
        trust_score=0.96,
    ),
    SourceConfig(
        domain="bceao.int",
        display_name="BCEAO Macro",
        tier="tier1",
        source_type="macro",
        parser_name="bceao_macro_parser",
        priority=40,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=30,
        min_delay_seconds=0.7,
        max_retries=2,
        backoff_factor=1.5,
        classification="official",
        trust_score=0.94,
    ),
    SourceConfig(
        domain="sikafinance.com",
        display_name="SikaFinance Historique",
        tier="tier1",
        source_type="market_data",
        parser_name="sikafinance_prices_parser",
        priority=50,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=20,
        min_delay_seconds=1.2,
        max_retries=2,
        backoff_factor=1.7,
        classification="semi_official",
        trust_score=0.86,
    ),
    SourceConfig(
        domain="richbourse.com",
        display_name="RichBourse",
        tier="tier2",
        source_type="market_data_secondary",
        parser_name="generic_prices_parser",
        priority=60,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=120,
        min_delay_seconds=0.1,
        max_retries=2,
        backoff_factor=1.7,
        classification="secondary",
        trust_score=0.7,
    ),
    SourceConfig(
        domain="africabourse.com",
        display_name="AfricaBourse",
        tier="tier2",
        source_type="market_data_secondary",
        parser_name="generic_prices_parser",
        priority=70,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=15,
        min_delay_seconds=1.2,
        max_retries=2,
        backoff_factor=1.7,
        classification="secondary",
        trust_score=0.68,
    ),
    SourceConfig(
        domain="jeuneafrique.com",
        display_name="Jeune Afrique RSS",
        tier="tier3",
        source_type="news",
        parser_name="rss_parser",
        priority=80,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=10,
        min_delay_seconds=1.5,
        max_retries=1,
        backoff_factor=1.4,
        classification="news",
        trust_score=0.5,
    ),
    SourceConfig(
        domain="apanews.net",
        display_name="APA News RSS",
        tier="tier3",
        source_type="news",
        parser_name="rss_parser",
        priority=90,
        enabled=True,
        verify_ssl=True,
        rate_limit_per_minute=10,
        min_delay_seconds=1.5,
        max_retries=1,
        backoff_factor=1.4,
        classification="news",
        trust_score=0.45,
    ),
)


def list_sources(active_only: bool = True) -> list[SourceConfig]:
    sources = [source for source in SOURCE_CATALOG if (source.enabled or not active_only)]
    return sorted(sources, key=lambda item: item.priority)


def list_sources_by_tier(active_only: bool = True) -> dict[str, list[SourceConfig]]:
    grouped: dict[str, list[SourceConfig]] = defaultdict(list)
    for source in list_sources(active_only=active_only):
        grouped[source.tier].append(source)
    return dict(grouped)


def get_source(domain: str) -> SourceConfig:
    for source in SOURCE_CATALOG:
        if source.domain == domain:
            return source
    raise KeyError(f"Unknown source domain: {domain}")


def as_records() -> list[dict[str, Any]]:
    return [asdict(source) for source in list_sources(active_only=False)]
