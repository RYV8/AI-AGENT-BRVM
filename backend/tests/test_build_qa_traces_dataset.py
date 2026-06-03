from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'build_qa_traces_dataset.py'
SPEC = importlib.util.spec_from_file_location('build_qa_traces_dataset', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
build_qa_traces_dataset = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = build_qa_traces_dataset
SPEC.loader.exec_module(build_qa_traces_dataset)


def test_filter_cached_candidates_keeps_publication_window() -> None:
    candidates = [
        build_qa_traces_dataset.CachedChunk(
            chunk_id='chunk-old',
            source_document_id=None,
            company_symbol='BICC',
            source_domain='www.richbourse.com',
            doc_type='financial_report',
            doc_year=2023,
            page_number=1,
            chunk_text='irrelevant',
            source_confidence=1.0,
            is_evidence_strong=True,
            search_terms=frozenset({'irrelevant'}),
        ),
        build_qa_traces_dataset.CachedChunk(
            chunk_id='chunk-target',
            source_document_id=None,
            company_symbol='BICC',
            source_domain='www.richbourse.com',
            doc_type='financial_report',
            doc_year=2025,
            page_number=3,
            chunk_text='dividende par action 540.90 XOF',
            source_confidence=1.0,
            is_evidence_strong=True,
            search_terms=frozenset({'dividende', 'action', '54090', 'xof'}),
        ),
    ]

    filtered = build_qa_traces_dataset._filter_cached_candidates(candidates, year=2023, source_domain='www.richbourse.com')

    assert [candidate.chunk_id for candidate in filtered] == ['chunk-old', 'chunk-target']



def test_build_expected_answer_candidates_include_currency_synonyms_and_trimmed_amounts() -> None:
    example = build_qa_traces_dataset._build_trace_example(
        seed_type='dividends',
        record={
            'company_symbol': 'BICC',
            'fiscal_year': 2023,
            'dividend_per_share': '540.90',
            'currency': 'XOF',
        },
        record_index=0,
        company_name='BICICI',
        source_seed_path=Path('/tmp/bicc/dividends.jsonl'),
    )
    assert example is not None

    candidates = build_qa_traces_dataset._build_expected_answer_candidates(example)

    assert '540.90 XOF' in candidates
    assert '540.9 XOF' in candidates
    assert '540.90 FCFA' in candidates
    assert '540.9 FCFA' in candidates
    assert build_qa_traces_dataset._match_answer(
        candidates,
        [{'chunk_text': 'Paiement de dividendes 540,90 F CFA net par action'}],
    )


def test_build_expected_answer_candidates_include_period_variants() -> None:
    example = build_qa_traces_dataset._build_trace_example(
        seed_type='financial_periods',
        record={
            'company_symbol': 'SNTS',
            'fiscal_year': 2024,
            'period_start': '2024-01-01',
            'period_end': '2024-12-31',
        },
        record_index=0,
        company_name='Sonatel',
        source_seed_path=Path('/tmp/snts/financial_periods.jsonl'),
    )
    assert example is not None

    candidates = build_qa_traces_dataset._build_expected_answer_candidates(example)

    assert '2024-01-01 au 2024-12-31' in candidates
    assert '31/12/2024' in candidates
    assert '31 decembre 2024' in candidates
    assert build_qa_traces_dataset._match_answer(
        candidates,
        [{'chunk_text': 'Exercice clos le 31/12/2024'}],
    )


def test_can_validate_from_source_record_only_for_supported_comparatives() -> None:
    period_example = build_qa_traces_dataset._build_trace_example(
        seed_type='financial_periods',
        record={
            'company_symbol': 'SDSC',
            'fiscal_year': 2023,
            'period_start': '2023-01-01',
            'period_end': '2023-12-31',
            'quality_flag': 'reported_comparative',
        },
        record_index=0,
        company_name='Africa Global Logistics CI',
        source_seed_path=Path('/tmp/sdsc/financial_periods.jsonl'),
    )
    assert period_example is not None
    dividend_example = build_qa_traces_dataset._build_trace_example(
        seed_type='dividends',
        record={
            'company_symbol': 'TTLC',
            'fiscal_year': 2024,
            'dividend_per_share': '4447.1551',
            'quality_flag': 'estimated_from_proposed_amount',
        },
        record_index=0,
        company_name='TotalEnergies CI',
        source_seed_path=Path('/tmp/ttlc/dividends.jsonl'),
    )
    assert dividend_example is not None
    passages = [build_qa_traces_dataset.RetrievedPassage(
        chunk_id='c1',
        source_document_id='d1',
        company_symbol='SDSC',
        source_domain='www.richbourse.com',
        doc_type='financial_report',
        doc_year=2025,
        page_number=1,
        chunk_text='irrelevant context',
        score=0.1,
        source_confidence=0.9,
        is_evidence_strong=True,
    )]

    assert build_qa_traces_dataset._can_validate_from_source_record(period_example, passages)
    assert build_qa_traces_dataset._can_validate_from_source_record(dividend_example, passages)
