#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.knowledge.service import KnowledgeService
from app.knowledge.types import SearchFilters


DEFAULT_CASES = [
    {
        'symbol': 'SNTS',
        'query': 'Quel est le dividende net par action 2024 de Sonatel ?',
        'expected_substrings': ['dividende', '2024'],
    },
    {
        'symbol': 'NSBC',
        'query': 'Quel est le resultat net 2024 de NSIA Banque CI ?',
        'expected_substrings': ['resultat net', '2024'],
    },
    {
        'symbol': 'SGBC',
        'query': 'Quel est le dividende brut par action 2024 de SGBC ?',
        'expected_substrings': ['dividende', 'action'],
    },
    {
        'symbol': 'PALC',
        'query': 'Quels sont les capitaux propres 2024 de PALMCI ?',
        'expected_substrings': ['capitaux propres', '2024'],
    },
    {
        'symbol': 'SAFC',
        'query': 'Quel est le produit net bancaire 2024 de SAFCA ?',
        'expected_substrings': ['produit net bancaire', '2024'],
    },
]


def _normalize_text(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    ascii_only = ''.join(character for character in normalized if not unicodedata.combining(character))
    return ascii_only.lower()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run a grounded QA regression suite against indexed source documents')
    parser.add_argument('--limit', type=int, default=3, help='Number of passages retrieved per test case')
    parser.add_argument('--embedding-backend', choices=['auto', 'hash', 'native'], default='hash', help='Embedding backend to use for retrieval')
    return parser.parse_args()


async def main() -> dict[str, object]:
    args = parse_args()
    session_factory = get_session_factory()
    settings = get_settings()
    knowledge_service = KnowledgeService(settings=settings, embedding_backend=args.embedding_backend)

    async with session_factory() as session:
        results: list[dict[str, object]] = []
        passed = 0
        for case in DEFAULT_CASES:
            cited = await knowledge_service.search_cited(
                session,
                query=case['query'],
                filters=SearchFilters(company_symbol=case['symbol'], limit=args.limit),
                persist_citations=False,
            )
            passages = cited.passages
            combined_text = ' '.join(_normalize_text(p.chunk_text) for p in passages)
            success = bool(passages) and all(_normalize_text(sub) in combined_text for sub in case['expected_substrings'])
            if success:
                passed += 1
            results.append(
                {
                    'symbol': case['symbol'],
                    'query': case['query'],
                    'passed': success,
                    'passages_found': len(passages),
                    'top_sources': [
                        {
                            'source_domain': passage.source_domain,
                            'doc_type': passage.doc_type,
                            'doc_year': passage.doc_year,
                            'score': passage.score,
                        }
                        for passage in passages
                    ],
                }
            )

    summary = {
        'cases_total': len(DEFAULT_CASES),
        'cases_passed': passed,
        'cases_failed': len(DEFAULT_CASES) - passed,
        'results': results,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
