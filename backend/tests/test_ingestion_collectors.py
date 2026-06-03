from __future__ import annotations

import json

import asyncio
from datetime import date

from app.ingestion.collectors import DocumentCollector, RichBourseCollector
from app.ingestion.gaps import GapRecorder
from app.ingestion.source_registry import get_source
from app.ingestion.types import FetchResult
from app.ingestion.raw_store import RawPayloadStore


class _FakeHTTPClient:
    def __init__(self, result: FetchResult) -> None:
        self.result = result
        self.calls: list[tuple[str, str]] = []

    async def fetch(self, url: str, source, method: str = 'GET', **kwargs) -> FetchResult:  # noqa: ANN001
        self.calls.append((method, url))
        return self.result


class _FakeHTTPClientByUrl:
    def __init__(self, results: dict[str, FetchResult]) -> None:
        self.results = results
        self.calls: list[tuple[str, str]] = []

    async def fetch(self, url: str, source, method: str = 'GET', **kwargs) -> FetchResult:  # noqa: ANN001
        self.calls.append((method, url))
        return self.results[url]


async def test_document_collector_resolves_richbourse_detail_url(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    richbourse_source = get_source('richbourse.com')

    index_result = FetchResult(
        request_url='https://www.richbourse.com/common/actualite/index/SNTS',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<html><body>'
            b'<a href="/common/actualite/details/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024">'
            b'SONATEL SN : Rapport d activites annuel - Exercice 2024'
            b'</a>'
            b'</body></html>'
        ),
    )
    raw_store.persist(
        source=richbourse_source,
        fetch_result=index_result,
        parser_name=richbourse_source.parser_name,
        classification=richbourse_source.classification,
        confidence=richbourse_source.trust_score,
    )

    resolver_result = FetchResult(
        request_url='https://www.richbourse.com/common/actualite/details/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024',
        status_code=200,
        headers={'content-type': 'application/pdf'},
        body=b'%PDF-1.4',
        response_url='https://www.richbourse.com/common/actualite/afficher-fichier/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024',
    )
    http_client = _FakeHTTPClient(resolver_result)
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='richbourse.com',
        index_url='https://www.richbourse.com/common/actualite/index/SNTS',
        company_symbol='SNTS',
        document_type='secondary_publication_notice',
    )

    assert len(documents) == 1
    assert documents[0].document_url == resolver_result.response_url
    assert documents[0].mime_type == 'application/pdf'
    assert outcome.errors == []
    assert http_client.calls == [
        (
            'GET',
            'https://www.richbourse.com/common/actualite/details/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024',
        )
    ]


async def test_document_collector_prefilters_richbourse_documents_by_target_year(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    richbourse_source = get_source('richbourse.com')

    index_result = FetchResult(
        request_url='https://www.richbourse.com/common/actualite/index/SNTS',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<html><body>'
            b'<a href="/common/actualite/details/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024">'
            b'SONATEL SN : Rapport d activites annuel - Exercice 2024'
            b'</a>'
            b'<a href="/common/actualite/details/25-07-2025-sonatel-sn-rapport-dactivites-1er-semestre-2025">'
            b'SONATEL SN : Rapport d activites - 1er semestre 2025'
            b'</a>'
            b'</body></html>'
        ),
    )
    raw_store.persist(
        source=richbourse_source,
        fetch_result=index_result,
        parser_name=richbourse_source.parser_name,
        classification=richbourse_source.classification,
        confidence=richbourse_source.trust_score,
    )

    annual_detail_url = 'https://www.richbourse.com/common/actualite/details/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024'
    semestrial_detail_url = 'https://www.richbourse.com/common/actualite/details/25-07-2025-sonatel-sn-rapport-dactivites-1er-semestre-2025'
    http_client = _FakeHTTPClientByUrl(
        {
            annual_detail_url: FetchResult(
                request_url=annual_detail_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
                response_url='https://www.richbourse.com/common/actualite/afficher-fichier/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024',
            ),
            semestrial_detail_url: FetchResult(
                request_url=semestrial_detail_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
                response_url='https://www.richbourse.com/common/actualite/afficher-fichier/25-07-2025-sonatel-sn-rapport-dactivites-1er-semestre-2025',
            ),
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='richbourse.com',
        index_url='https://www.richbourse.com/common/actualite/index/SNTS',
        company_symbol='SNTS',
        document_type='secondary_publication_notice',
        target_year=2024,
    )

    assert len(documents) == 1
    assert documents[0].document_url.endswith('18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024')
    assert documents[0].document_date is not None
    assert documents[0].document_date.isoformat() == '2025-04-18'
    assert outcome.errors == []
    assert http_client.calls == [('GET', annual_detail_url)]




async def test_document_collector_resolves_emitter_ebook_page_to_pdf(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    issuer_source = get_source('emitteurs')

    index_result = FetchResult(
        request_url='https://www.cie.ci/publications',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<html><body>'
            b'<a href="https://www.cie.ci/ebook/rapport_annuel_cie_2023">Rapport annuel 2023</a>'
            b'</body></html>'
        ),
    )
    raw_store.persist(
        source=issuer_source,
        fetch_result=index_result,
        parser_name=issuer_source.parser_name,
        classification=issuer_source.classification,
        confidence=issuer_source.trust_score,
    )

    ebook_url = 'https://www.cie.ci/ebook/rapport_annuel_cie_2023'
    http_client = _FakeHTTPClientByUrl(
        {
            ebook_url: FetchResult(
                request_url=ebook_url,
                status_code=200,
                headers={'content-type': 'text/html'},
                body=(
                    b'<html>'
                    b'<head><title>RAPPORT ANNUEL 2023</title></head>'
                    b'<body><script>'
                    b"var config = { PDFFile : 'docs/rapport_annuel_cie_2023_[*,2,true].pdf' };"
                    b'</script></body>'
                    b'</html>'
                ),
                response_url=ebook_url,
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='emitteurs',
        index_url='https://www.cie.ci/publications',
        company_symbol='CIEC',
        document_type='issuer_site_publication',
        target_year=2023,
    )

    assert len(documents) == 1
    assert documents[0].document_url == 'https://www.cie.ci/ebook/rapport_annuel_cie_2023/docs/rapport_annuel_cie_2023_[*,2,true].pdf'
    assert documents[0].title == 'RAPPORT ANNUEL 2023'
    assert documents[0].mime_type == 'application/pdf'
    assert outcome.errors == []
    assert http_client.calls == [('GET', ebook_url)]


async def test_document_collector_resolves_emitter_wedia_variation_url_to_pdf(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    issuer_source = get_source('emitteurs')

    index_url = 'https://totalenergies.ci/espace-actionnaires/assemblees-generales-dactionnaires'
    wedia_url = (
        'https://dxm.content-center.totalenergies.com/api/wedia/dam/variation/'
        'xysh7dg731ta7iits3dgjdni8o/original,default?download=true'
    )
    index_result = FetchResult(
        request_url=index_url,
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<html><body>'
            b'<a href="https://dxm.content-center.totalenergies.com/api/wedia/dam/variation/xysh7dg731ta7iits3dgjdni8o/original,default?download=true">'
            b'Rapport Annuel 2024'
            b'</a>'
            b'</body></html>'
        ),
    )
    raw_store.persist(
        source=issuer_source,
        fetch_result=index_result,
        parser_name=issuer_source.parser_name,
        classification=issuer_source.classification,
        confidence=issuer_source.trust_score,
    )

    http_client = _FakeHTTPClientByUrl(
        {
            wedia_url: FetchResult(
                request_url=wedia_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
                response_url=wedia_url,
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='emitteurs',
        index_url=index_url,
        company_symbol='TTLC',
        document_type='issuer_site_publication',
        target_year=2024,
    )

    assert len(documents) == 1
    assert documents[0].document_url == wedia_url
    assert documents[0].title == 'Rapport Annuel 2024'
    assert documents[0].mime_type == 'application/pdf'
    assert outcome.errors == []
    assert http_client.calls == [('GET', wedia_url)]


async def test_document_collector_discovers_emitter_ajax_pdf_feed(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    issuer_source = get_source('emitteurs')

    index_url = 'https://www.orange.ci/fr/communique-de-presse.html'
    feed_url = 'https://www.orange.ci/cote_expert_system/generatedJsps/fetchdata_4.jsp'
    index_result = FetchResult(
        request_url=index_url,
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<html><body><script>'
            b"$.ajax({url : '/cote_expert_system/generatedJsps/fetchdata_4.jsp', type: 'POST', dataType : 'json', data : {lng: 'fr', cid: '15'}, success : function(json){}});"
            b'</script></body></html>'
        ),
    )
    raw_store.persist(
        source=issuer_source,
        fetch_result=index_result,
        parser_name=issuer_source.parser_name,
        classification=issuer_source.classification,
        confidence=issuer_source.trust_score,
    )

    row_payload = {
        'global_information': [
            {
                'document_name': ['Bilan 2020 Cluster Orange CI'],
                'author': ["Orange Cote d'Ivoire"],
                'pdf_url': ['/cote_pages/uploads/1/other/RapportRSE-version-electronique5_compressed.pdf'],
                'date2': [['2021-06-24', '']],
            }
        ]
    }
    feed_payload = json.dumps(
        {'result_qry_content_catalog': {'data': [[15, 531, 531, '24/06/2021 17:32:27', 'published', 1, 'fr', json.dumps(row_payload)]]}}
    ).encode('utf-8')

    http_client = _FakeHTTPClientByUrl(
        {
            feed_url: FetchResult(
                request_url=feed_url,
                request_method='POST',
                request_body=b'lng=fr&cid=15',
                status_code=200,
                headers={'content-type': 'application/json'},
                body=feed_payload,
                response_url=feed_url,
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='emitteurs',
        index_url=index_url,
        company_symbol='ORAC',
        document_type='issuer_site_publication',
        target_year=2020,
    )

    assert len(documents) == 1
    assert documents[0].title == 'Bilan 2020 Cluster Orange CI'
    assert documents[0].document_url == 'https://www.orange.ci/cote_pages/uploads/1/other/RapportRSE-version-electronique5_compressed.pdf'
    assert documents[0].mime_type == 'application/pdf'
    assert outcome.errors == []
    assert http_client.calls == [('POST', feed_url)]


async def test_document_collector_expands_africabourse_bulletin_pdf_by_content(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    africabourse_source = get_source('africabourse.com')

    bulletin_url = 'https://www.africabourse.com/uploads/resourceDoc/example.pdf'
    index_result = FetchResult(
        request_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<table class="table w-100">'
            b'<tr><td>BOC 25/03/2025</td><td><a href="/uploads/resourceDoc/example.pdf">Telecharger</a></td></tr>'
            b'</table>'
        ),
    )
    raw_store.persist(
        source=africabourse_source,
        fetch_result=index_result,
        parser_name=africabourse_source.parser_name,
        classification=africabourse_source.classification,
        confidence=africabourse_source.trust_score,
    )

    http_client = _FakeHTTPClientByUrl(
        {
            bulletin_url: FetchResult(
                request_url=bulletin_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    AVIS
    Entité         N°                Nature                                    Objet

    BRVM           141-2025          Paiement de dividendes                    Paiement de dividendes - Exercice 2024 - NSIA BANQUE CI

    COMMUNIQUES
    Emetteur           N°                 Nature                               Objet

    NSBC               20250325           Etats financiers                     Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA
                                                                               BANQUE CI
    ECOBANK TG         20250325-1         Etats financiers                     Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - ETI
                                                                               TG
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        company_symbol='NSBC',
        document_type='secondary_bulletin',
        target_year=2024,
    )

    assert len(documents) == 2
    assert documents[0].document_url == bulletin_url
    assert documents[0].document_type == 'secondary_dividend_notice'
    assert documents[0].company_symbol == 'NSBC'
    assert documents[1].title == 'NSBC - Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA BANQUE CI'
    assert documents[1].company_symbol == 'NSBC'
    assert all('ETI TG' not in document.title for document in documents)
    assert outcome.errors == []
    assert http_client.calls == [('GET', bulletin_url)]



async def test_document_collector_matches_bici_ci_alias_from_africabourse_bulletin(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    africabourse_source = get_source('africabourse.com')

    bulletin_url = 'https://www.africabourse.com/uploads/resourceDoc/bici.pdf'
    index_result = FetchResult(
        request_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<table class="table w-100">'
            b'<tr><td>BOC 28/03/2025</td><td><a href="/uploads/resourceDoc/bici.pdf">Telecharger</a></td></tr>'
            b'</table>'
        ),
    )
    raw_store.persist(
        source=africabourse_source,
        fetch_result=index_result,
        parser_name=africabourse_source.parser_name,
        classification=africabourse_source.classification,
        confidence=africabourse_source.trust_score,
    )

    http_client = _FakeHTTPClientByUrl(
        {
            bulletin_url: FetchResult(
                request_url=bulletin_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    COMMUNIQUES
    Emetteur           N°                 Nature                               Objet

    BICI CI            20250328-1         Communiqué-Avis de Convocation       Avis de convocation - Assemblée Générale Ordinaire - BICICI
    BICI CI            20250328-2         Etats financiers                     Etats financiers - Exercice 2024 - BICI CI
    ECOBANK TG         20250328-3         Etats financiers                     Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - ETI
                                                                               TG
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        company_symbol='BICC',
        document_type='secondary_bulletin',
    )

    assert len(documents) == 2
    assert {document.document_type for document in documents} == {'secondary_bulletin_notice', 'secondary_financial_notice'}
    assert all(document.company_symbol == 'BICC' for document in documents)
    assert all(document.title.startswith('BICI CI -') for document in documents)
    assert outcome.errors == []
    assert http_client.calls == [('GET', bulletin_url)]


async def test_document_collector_keeps_anchored_africabourse_operations_notice_without_explicit_fiscal_year(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    africabourse_source = get_source('africabourse.com')

    bulletin_url = 'https://www.africabourse.com/uploads/resourceDoc/dividend.pdf'
    index_result = FetchResult(
        request_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<table class="table w-100">'
            b'<tr><td>BOC 25/06/2025</td><td><a href="/uploads/resourceDoc/dividend.pdf">Telecharger</a></td></tr>'
            b'</table>'
        ),
    )
    raw_store.persist(
        source=africabourse_source,
        fetch_result=index_result,
        parser_name=africabourse_source.parser_name,
        classification=africabourse_source.classification,
        confidence=africabourse_source.trust_score,
    )

    http_client = _FakeHTTPClientByUrl(
        {
            bulletin_url: FetchResult(
                request_url=bulletin_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    OPERATIONS EN COURS
    Emetteur                               Opération

    NSBC                                   Paiement de dividendes de 759,2612 F CFA par action (IRVM applicable de 12 % pour les personnes physiques et 10 % pour
                                           les personnes morales), le 09/07/2025
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        company_symbol='NSBC',
        document_type='secondary_bulletin',
        target_year=2024,
        anchor_dates={date(2025, 6, 24)},
    )

    assert len(documents) == 1
    assert documents[0].document_type == 'secondary_dividend_notice'
    assert documents[0].company_symbol == 'NSBC'
    assert documents[0].title.startswith('NSBC - Paiement de dividendes de 759,2612 F CFA par action')
    assert outcome.errors == []
    assert http_client.calls == [('GET', bulletin_url)]


async def test_document_collector_uses_anchor_dates_for_africabourse_bulletins(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    africabourse_source = get_source('africabourse.com')

    bulletin_url = 'https://www.africabourse.com/uploads/resourceDoc/match.pdf'
    other_bulletin_url = 'https://www.africabourse.com/uploads/resourceDoc/other.pdf'
    index_result = FetchResult(
        request_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        status_code=200,
        headers={'content-type': 'text/html'},
        body=(
            b'<table class="table w-100">'
            b'<tr><td>BOC 25/03/2025</td><td><a href="/uploads/resourceDoc/match.pdf">Telecharger</a></td></tr>'
            b'<tr><td>BOC 04/04/2025</td><td><a href="/uploads/resourceDoc/other.pdf">Telecharger</a></td></tr>'
            b'</table>'
        ),
    )
    raw_store.persist(
        source=africabourse_source,
        fetch_result=index_result,
        parser_name=africabourse_source.parser_name,
        classification=africabourse_source.classification,
        confidence=africabourse_source.trust_score,
    )

    http_client = _FakeHTTPClientByUrl(
        {
            bulletin_url: FetchResult(
                request_url=bulletin_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            )
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    COMMUNIQUES
    Emetteur           N°                 Nature                               Objet

    NSBC               20250325           Etats financiers                     Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA
                                                                               BANQUE CI
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        company_symbol='NSBC',
        document_type='secondary_bulletin',
        target_year=2024,
        anchor_dates={date(2025, 3, 25)},
    )

    assert len(documents) == 1
    assert documents[0].company_symbol == 'NSBC'
    assert documents[0].title == 'NSBC - Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA BANQUE CI'
    assert outcome.errors == []
    assert http_client.calls == [('GET', bulletin_url)]


async def test_document_collector_expands_africabourse_publication_card_when_pdf_is_really_a_bulletin(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')

    pdf_url = 'https://www.africabourse.com/uploads/publicationDoc/sodeci_generic.pdf'
    http_client = _FakeHTTPClientByUrl(
        {
            'https://www.africabourse.com/getresource': FetchResult(
                request_url='https://www.africabourse.com/getresource',
                request_method='POST',
                request_body=b'pubid=82&locale=fr',
                status_code=200,
                headers={'content-type': 'text/html'},
                body=(
                    b'<div class="row pt-2">'
                    b'<div class="col-8"><h5 class="font-weight-bold">Etats financiers - Exercice 2024 - SODE CI</h5></div>'
                    b'<div class="col"><a href="/uploads/publicationDoc/sodeci_generic.pdf" download class="btn btn-primary btn-sm btn-block">Telecharger</a></div>'
                    b'</div>'
                    b'<div class="d-flex bd-highlight" style="font-size: small;border-bottom:1px solid lightgrey;">'
                    b'<div class="p-2 bd-highlight"><i class="far fa-folder"></i> Emetteur</div>'
                    b'<div class="ml-auto p-2 bd-highlight"><span class="pr-2"><i class="far fa-clock"></i> 30/04/2025</span></div>'
                    b'</div>'
                ),
            ),
            pdf_url: FetchResult(
                request_url=pdf_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            ),
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    AVIS
    Entité         N°                Nature                                    Objet

    SODECI         20250430-6        Etats financiers                        Etats financiers - Exercice 2024 - SODE CI
    SAFCA CI       20250430-7        Etats financiers                        Etats financiers - Exercice 2024 - SAFCA CI
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/nos_publication/?pubid=82&locale=fr',
        company_symbol='SDCC',
        document_type='secondary_publication',
        target_year=2024,
    )

    assert len(documents) == 1
    assert documents[0].document_url == pdf_url
    assert documents[0].company_symbol == 'SDCC'
    assert documents[0].document_type == 'secondary_financial_notice'
    assert documents[0].title == 'SODECI - Etats financiers - Exercice 2024 - SODE CI'
    assert outcome.errors == []
    assert http_client.calls == [
        ('POST', 'https://www.africabourse.com/getresource'),
        ('GET', pdf_url),
    ]

async def test_document_collector_classifies_africabourse_issuer_pdf_by_content(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')

    pdf_url = 'https://www.africabourse.com/uploads/publicationDoc/nsbc_generic.pdf'
    http_client = _FakeHTTPClientByUrl(
        {
            'https://www.africabourse.com/getresource': FetchResult(
                request_url='https://www.africabourse.com/getresource',
                request_method='POST',
                request_body=b'pubid=5&locale=fr',
                status_code=200,
                headers={'content-type': 'text/html'},
                body=(
                    b'<div class="row pt-2">'
                    b'<div class="col-8"><h5 class="font-weight-bold">Communication Financiere 2024</h5></div>'
                    b'<div class="col"><a href="/uploads/publicationDoc/nsbc_generic.pdf" download class="btn btn-primary btn-sm btn-block">Telecharger</a></div>'
                    b'</div>'
                    b'<div class="d-flex bd-highlight" style="font-size: small;border-bottom:1px solid lightgrey;">'
                    b'<div class="p-2 bd-highlight"><i class="far fa-folder"></i> Emetteur</div>'
                    b'<div class="ml-auto p-2 bd-highlight"><span class="pr-2"><i class="far fa-clock"></i> 07/02/2025</span></div>'
                    b'</div>'
                ),
            ),
            pdf_url: FetchResult(
                request_url=pdf_url,
                status_code=200,
                headers={'content-type': 'application/pdf'},
                body=b'%PDF-1.4',
            ),
        }
    )
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    collector._extract_pdf_text = lambda payload_path: '''
    NSIA BANQUE CI
    COMMUNICATION FINANCIERE 2024
    ETATS FINANCIERS CERTIFIES PAR LES COMMISSAIRES AUX COMPTES - EXERCICE 2024
    '''

    documents, outcome = await collector.discover_pdf_documents(
        source_domain='africabourse.com',
        index_url='https://www.africabourse.com/nos_publication/?pubid=5&locale=fr',
        company_symbol='NSBC',
        document_type='secondary_publication',
        target_year=2024,
    )

    assert len(documents) == 1
    assert documents[0].document_url == pdf_url
    assert documents[0].company_symbol == 'NSBC'
    assert documents[0].document_type == 'secondary_financial_notice'
    assert documents[0].title == 'NSBC - Communication Financiere 2024'
    assert outcome.errors == []
    assert http_client.calls == [
        ('POST', 'https://www.africabourse.com/getresource'),
        ('GET', pdf_url),
    ]


class _ConcurrentPriceHTTPClientByUrl:
    def __init__(self, results: dict[str, FetchResult]) -> None:
        self.results = results
        self.calls: list[tuple[str, str]] = []
        self.page_three_started = asyncio.Event()

    async def fetch(self, url: str, source, method: str = 'GET', **kwargs) -> FetchResult:  # noqa: ANN001
        self.calls.append((method, url))
        if url.endswith('?page=2'):
            await asyncio.wait_for(self.page_three_started.wait(), timeout=0.2)
        elif url.endswith('?page=3'):
            self.page_three_started.set()
        return self.results[url]


def _richbourse_price_page(*, row_date: str, close_price: str, volume: str, last_page: int) -> bytes:
    pagination = ''.join(f'<a href="?page={page}">{page}</a>' for page in range(2, last_page + 1))
    return (
        '<html><body>'
        f'{pagination}'
        '<table>'
        '<tr>'
        f'<td>{row_date}</td>'
        '<td>-</td>'
        '<td>1 000 000</td>'
        '<td>-</td>'
        f'<td>{volume}</td>'
        f'<td>{close_price}</td>'
        f'<td>{volume}</td>'
        '</tr>'
        '</table>'
        '</body></html>'
    ).encode()


async def test_richbourse_collector_batches_additional_pages(tmp_path) -> None:
    raw_store = RawPayloadStore(tmp_path)
    gap_recorder = GapRecorder(tmp_path / 'gaps.jsonl')
    base_url = 'https://www.richbourse.com/common/variation/historique/BICC'

    http_client = _ConcurrentPriceHTTPClientByUrl(
        {
            base_url: FetchResult(
                request_url=base_url,
                status_code=200,
                headers={'content-type': 'text/html'},
                body=_richbourse_price_page(row_date='25/04/2026', close_price='5 000', volume='100', last_page=3),
            ),
            f'{base_url}?page=2': FetchResult(
                request_url=f'{base_url}?page=2',
                status_code=200,
                headers={'content-type': 'text/html'},
                body=_richbourse_price_page(row_date='24/04/2026', close_price='4 980', volume='120', last_page=3),
            ),
            f'{base_url}?page=3': FetchResult(
                request_url=f'{base_url}?page=3',
                status_code=200,
                headers={'content-type': 'text/html'},
                body=_richbourse_price_page(row_date='31/12/2015', close_price='2 100', volume='90', last_page=3),
            ),
        }
    )
    collector = RichBourseCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder, page_batch_size=2)

    records, outcome = await collector.collect_prices(
        path_symbol='BICC',
        company_symbol='BICC',
        start_date=date(2016, 1, 1),
        end_date=date(2026, 4, 25),
    )

    assert outcome.errors == []
    assert outcome.warnings == []
    assert len(records) == 2
    assert [record.trade_date.isoformat() for record in records] == ['2026-04-24', '2026-04-25']
    assert [call[1] for call in http_client.calls] == [
        base_url,
        f'{base_url}?page=2',
        f'{base_url}?page=3',
    ]
