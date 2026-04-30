from __future__ import annotations

import json

from datetime import date

from app.ingestion.parsers import (
    parse_africabourse_bulletin_pdf_text,
    parse_africabourse_bulletins_officiels,
    parse_africabourse_publication_cards,
    parse_brvm_prices_csv,
    parse_document_links,
    parse_generated_jsp_pdf_feed,
    parse_richbourse_last_page,
    parse_richbourse_prices_html,
    parse_sikafinance_prices_html,
)



def test_parse_brvm_prices_csv() -> None:
    payload = 'date,open,high,low,close,volume,value_traded\n2025-01-02,100,105,99,103,1200,123000\n'
    records = parse_brvm_prices_csv(payload, symbol='SNTS')

    assert len(records) == 1
    assert records[0].symbol == 'SNTS'
    assert str(records[0].close_price) == '103'



def test_parse_sikafinance_prices_html_current_structure() -> None:
    payload = '''
    <table>
      <thead>
        <tr>
          <th>Date</th><th>Cloture</th><th>Plus bas</th><th>Plus haut</th><th>Ouverture</th><th>Volume Titres</th><th>Volume FCFA</th><th>Variation %</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>02/01/2025</td><td class="bold quote_up">102</td><td>98</td><td>104</td><td>100</td><td>1 500</td><td>153 000</td><td>2,00%</td>
        </tr>
      </tbody>
    </table>
    '''
    records = parse_sikafinance_prices_html(payload, symbol='SNTS')

    assert len(records) == 1
    assert str(records[0].open_price) == '100'
    assert str(records[0].high_price) == '104'
    assert str(records[0].value_traded) == '153000'



def test_parse_richbourse_prices_html_uses_normal_close() -> None:
    payload = '''
    <table class="table table-striped table-bordered t">
      <tbody>
        <tr data-key="0">
          <td>02/01/2025</td>
          <td><span>1.25%</span></td>
          <td>123 000</td>
          <td><span>103</span></td>
          <td>1 220</td>
          <td><span>102</span></td>
          <td>1 200</td>
        </tr>
      </tbody>
    </table>
    '''
    records = parse_richbourse_prices_html(payload, symbol='SNTS')

    assert len(records) == 1
    assert str(records[0].close_price) == '102'
    assert str(records[0].open_price) == '102'
    assert records[0].volume == 1200
    assert str(records[0].value_traded) == '123000'



def test_parse_richbourse_last_page() -> None:
    payload = '''
    <ul class="pagination justify-content-center">
      <li><a href="/common/variation/historique/SNTS?page=2">2</a></li>
      <li class="last"><a href="/common/variation/historique/SNTS?page=321">Fin</a></li>
    </ul>
    '''
    assert parse_richbourse_last_page(payload) == 321



def test_parse_document_links_finds_explicit_pdf() -> None:
    payload = '''
    <html><body>
      <a href="/docs/report-2024.pdf">Rapport annuel</a>
      <a href="/docs/page.html">Page</a>
    </body></html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='brvm.org',
        base_url='https://www.brvm.org/emetteurs/SNTS',
        company_symbol='SNTS',
        document_type='issuer_publication',
    )

    assert len(docs) == 1
    assert docs[0].document_url.endswith('report-2024.pdf')
    assert docs[0].title == 'Rapport annuel'



def test_parse_document_links_finds_embedded_pdf_file() -> None:
    payload = '''
    <html>
      <head><title>RAPPORT DE GESTION 2023</title></head>
      <body>
        <script>
          var config = { PDFFile : 'docs/SODECI_RAPPORT_DE_GESTION_2023_[*,2,true].pdf' };
        </script>
      </body>
    </html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='emitteurs',
        base_url='https://sodeci.ci/publications/rapport_de_gestion_2023/',
        company_symbol='SDCC',
        document_type='issuer_site_publication',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://sodeci.ci/publications/rapport_de_gestion_2023/docs/SODECI_RAPPORT_DE_GESTION_2023_[*,2,true].pdf'
    assert docs[0].title == 'RAPPORT DE GESTION 2023'



def test_parse_document_links_supports_richbourse_detail_pages() -> None:
    payload = '''
    <html><body>
      <a href="/common/actualite/details/16-02-2026-sonatel-sn-etats-financiers-2025">SONATEL SN : Etats financiers 2025</a>
    </body></html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='richbourse.com',
        base_url='https://www.richbourse.com/common/actualite/index/SNTS',
        company_symbol='SNTS',
        document_type='secondary_publication_notice',
    )

    assert len(docs) == 1
    assert docs[0].document_url.endswith('16-02-2026-sonatel-sn-etats-financiers-2025')
    assert docs[0].title == 'SONATEL SN : Etats financiers 2025'
    assert docs[0].document_date is not None
    assert docs[0].document_date.isoformat() == '2026-02-16'




def test_parse_document_links_supports_emitter_ebook_pages() -> None:
    payload = '''
    <html><body>
      <a href="https://www.cie.ci/ebook/rapport_annuel_cie_2023">Rapport annuel 2023</a>
    </body></html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='emitteurs',
        base_url='https://www.cie.ci/publications',
        company_symbol='CIEC',
        document_type='issuer_site_publication',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://www.cie.ci/ebook/rapport_annuel_cie_2023'
    assert docs[0].mime_type is None
    assert docs[0].title == 'Rapport annuel 2023'



def test_parse_document_links_resolves_embedded_pdf_for_ebook_page_without_trailing_slash() -> None:
    payload = '''
    <html>
      <head><title>RAPPORT ANNUEL 2023</title></head>
      <body>
        <script>
          var config = { PDFFile : 'docs/rapport_annuel_cie_2023_[*,2,true].pdf' };
        </script>
      </body>
    </html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='emitteurs',
        base_url='https://www.cie.ci/ebook/rapport_annuel_cie_2023',
        company_symbol='CIEC',
        document_type='issuer_site_publication',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://www.cie.ci/ebook/rapport_annuel_cie_2023/docs/rapport_annuel_cie_2023_[*,2,true].pdf'
    assert docs[0].title == 'RAPPORT ANNUEL 2023'
    assert docs[0].mime_type == 'application/pdf'


def test_parse_document_links_supports_emitter_wedia_variation_urls() -> None:
    payload = '''
    <html><body>
      <a href="https://dxm.content-center.totalenergies.com/api/wedia/dam/variation/xysh7dg731ta7iits3dgjdni8o/original,default?download=true">Rapport Annuel 2024</a>
    </body></html>
    '''
    docs = parse_document_links(
        payload,
        source_domain='emitteurs',
        base_url='https://totalenergies.ci/espace-actionnaires/assemblees-generales-dactionnaires',
        company_symbol='TTLC',
        document_type='issuer_site_publication',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://dxm.content-center.totalenergies.com/api/wedia/dam/variation/xysh7dg731ta7iits3dgjdni8o/original,default?download=true'
    assert docs[0].title == 'Rapport Annuel 2024'
    assert docs[0].mime_type is None


def test_parse_generated_jsp_pdf_feed_extracts_pdf_cards() -> None:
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
    payload = json.dumps(
        {'result_qry_content_catalog': {'data': [[15, 531, 531, '24/06/2021 17:32:27', 'published', 1, 'fr', json.dumps(row_payload)]]}}
    )
    docs = parse_generated_jsp_pdf_feed(
        payload,
        base_url='https://www.orange.ci/fr/communique-de-presse.html',
        company_symbol='ORAC',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://www.orange.ci/cote_pages/uploads/1/other/RapportRSE-version-electronique5_compressed.pdf'
    assert docs[0].title == 'Bilan 2020 Cluster Orange CI'
    assert docs[0].document_date is not None
    assert docs[0].document_date.isoformat() == '2021-06-24'
    assert docs[0].mime_type == 'application/pdf'


def test_parse_africabourse_bulletins_officiels_extracts_pdf_rows() -> None:
    payload = '''
    <table class="table w-100">
      <tr>
        <td>BOC 08/04/2026</td>
        <td><a href="/uploads/resourceDoc/729d868404371fa6a350162e890acd4f.pdf">Telecharger</a></td>
      </tr>
    </table>
    '''

    docs = parse_africabourse_bulletins_officiels(
        payload,
        base_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://www.africabourse.com/uploads/resourceDoc/729d868404371fa6a350162e890acd4f.pdf'
    assert docs[0].title == 'BOC 08/04/2026'
    assert docs[0].document_date.isoformat() == '2026-04-08'
    assert docs[0].mime_type == 'application/pdf'


def test_parse_africabourse_publication_cards_extracts_emitter_pdf() -> None:
    payload = '''
    <div class="row pt-2">
      <div class="col-8">
        <h5 class="font-weight-bold">Newsletter Janvier 2025</h5>
      </div>
      <div class="col">
        <a href="/uploads/publicationDoc/3d17a0f7d7a80b7be96baa32a6635c96.pdf" download class="btn btn-primary btn-sm btn-block">Telecharger</a>
      </div>
    </div>
    <div class="d-flex bd-highlight" style="font-size: small;border-bottom:1px solid lightgrey;">
      <div class="p-2 bd-highlight">
        <i class="far fa-folder"></i> Emetteur
      </div>
      <div class="ml-auto p-2 bd-highlight">
        <span class="pr-2"><i class="far fa-clock"></i> 07/02/2025</span>
      </div>
    </div>
    '''

    docs = parse_africabourse_publication_cards(
        payload,
        base_url='https://www.africabourse.com/nos_publication/',
    )

    assert len(docs) == 1
    assert docs[0].document_url == 'https://www.africabourse.com/uploads/publicationDoc/3d17a0f7d7a80b7be96baa32a6635c96.pdf'
    assert docs[0].title == 'Newsletter Janvier 2025'
    assert docs[0].document_type == 'secondary_issuer_publication'
    assert docs[0].document_date.isoformat() == '2025-02-07'
    assert docs[0].mime_type == 'application/pdf'


def test_parse_africabourse_bulletin_pdf_text_extracts_company_notice_rows() -> None:
    payload = '''
    AVIS
    Entité         N°                Nature                                    Objet

    BRVM           141-2025          Paiement de dividendes                    Paiement de dividendes - Exercice 2024 - NSIA BANQUE CI

    COMMUNIQUES
    Emetteur           N°                 Nature                               Objet

    NSBC               20250325           Etats financiers                     Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA
                                                                               BANQUE CI
    ECOBANK CI         20250325-1         Etats financiers                     Rapport d'activités annuel - Exercice 2024 - ECOBANK CI (Annule et remplace le
                                                                               précédent)
    '''

    docs = parse_africabourse_bulletin_pdf_text(
        payload,
        document_url='https://www.africabourse.com/uploads/resourceDoc/example.pdf',
        document_date=date(2025, 3, 25),
        discovered_from_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
    )

    assert len(docs) == 3
    assert docs[0].document_type == 'secondary_dividend_notice'
    assert docs[0].title == 'BRVM - Paiement de dividendes - Exercice 2024 - NSIA BANQUE CI'
    assert docs[1].document_type == 'secondary_financial_notice'
    assert docs[1].title == 'NSBC - Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA BANQUE CI'
    assert docs[1].document_date == date(2025, 3, 25)
    assert docs[2].title.endswith('ECOBANK CI (Annule et remplace le précédent)')
    assert all(doc.document_url == 'https://www.africabourse.com/uploads/resourceDoc/example.pdf' for doc in docs)



def test_parse_africabourse_bulletin_pdf_text_extracts_operations_en_cours_rows() -> None:
    payload = '''
    OPERATIONS EN COURS
    Emetteur                               Opération

    NSBC                                   Paiement de dividendes de 759,2612 F CFA par action (IRVM applicable de 12 % pour les personnes physiques et 10 % pour
                                           les personnes morales), le 09/07/2025
    CORIS BANK INTERNATIONAL               Paiement de dividendes de 555 F CFA net par action, le 07/07/2025
    '''

    docs = parse_africabourse_bulletin_pdf_text(
        payload,
        document_url='https://www.africabourse.com/uploads/resourceDoc/example.pdf',
        document_date=date(2025, 6, 25),
        discovered_from_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
    )

    assert len(docs) == 2
    assert docs[0].document_type == 'secondary_dividend_notice'
    assert docs[0].title == 'NSBC - Paiement de dividendes de 759,2612 F CFA par action (IRVM applicable de 12 % pour les personnes physiques et 10 % pour les personnes morales), le 09/07/2025'
    assert docs[0].document_date == date(2025, 6, 25)
    assert docs[1].title == 'CORIS BANK INTERNATIONAL - Paiement de dividendes de 555 F CFA net par action, le 07/07/2025'
    assert all(doc.document_url == 'https://www.africabourse.com/uploads/resourceDoc/example.pdf' for doc in docs)
