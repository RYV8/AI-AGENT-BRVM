from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompanySourceProfile:
    symbol: str
    sika_market_code: str | None = None
    richbourse_symbol: str | None = None
    website_url: str | None = None
    investor_relations_url: str | None = None
    extra_document_urls: tuple[str, ...] = ()


COMPANY_SOURCE_PROFILES: dict[str, CompanySourceProfile] = {
    'BICC': CompanySourceProfile(
        symbol='BICC',
        sika_market_code='BICC.ci',
        richbourse_symbol='BICC',
        website_url='https://bicici.ci/',
        investor_relations_url='https://www.bicibourse.ci/nos-publications/',
        extra_document_urls=(
            'https://www.bicibourse.ci/nos-publications/oeil-du-marche/',
            'https://www.bicibourse.ci/nos-publications/flash-news/',
            'https://www.bicibourse.ci/nous-connaitre/indicateurs-cles/',
        ),
    ),
    'BOAB': CompanySourceProfile(
        symbol='BOAB',
        sika_market_code='BOAB.bj',
        richbourse_symbol='BOAB',
        website_url='https://www.boabenin.com/',
        investor_relations_url='https://www.boabenin.com/institutionnels/communication-financiere/',
    ),
    'BOAC': CompanySourceProfile(
        symbol='BOAC',
        sika_market_code='BOAC.ci',
        richbourse_symbol='BOAC',
        website_url='https://boacoteivoire.com/',
        investor_relations_url='https://boacoteivoire.com/institutionnels/communication-financiere/',
    ),
    'BOAN': CompanySourceProfile(
        symbol='BOAN',
        sika_market_code='BOAN.ne',
        richbourse_symbol='BOAN',
        website_url='https://www.boaniger.com/',
        investor_relations_url='https://www.boaniger.com/institutionnels/communication-financiere/',
    ),
    'CFAC': CompanySourceProfile(
        symbol='CFAC',
        sika_market_code='CFAC.ci',
        richbourse_symbol='CFAC',
        website_url='https://www.cfao.com/',
        investor_relations_url='https://www.cfao.com/',
    ),
    'CIEC': CompanySourceProfile(
        symbol='CIEC',
        sika_market_code='CIEC.ci',
        richbourse_symbol='CIEC',
        website_url='https://www.cie.ci/',
        investor_relations_url='https://www.cie.ci/publications',
    ),
    'ETIT': CompanySourceProfile(
        symbol='ETIT',
        sika_market_code='ETIT.tg',
        richbourse_symbol='ETIT',
        website_url='https://ecobank.com/group',
        investor_relations_url='https://ecobank.com/group/investor-relations',
        extra_document_urls=(
            'https://ecobank.com/group/investor-relations/key-figures',
            'https://ecobank.com/group/investor-relations/key-figures/performance',
            'https://ecobank.com/group/investor-relations/key-figures/annual-general-meeting',
            'https://ecobank.com/group/investor-relations/key-figures/dividend-policy',
            'https://ecobank.com/group/investor-relations/key-figures/investor-events',
            'https://ecobank.com/group/investor-relations/corporate-governance',
        ),
    ),
    'NSBC': CompanySourceProfile(
        symbol='NSBC',
        sika_market_code='NSBC.ci',
        richbourse_symbol='NSBC',
        website_url='https://www.nsiabanque.ci/',
        investor_relations_url='https://www.nsiabanque.ci/resultats/',
        extra_document_urls=(
            'https://www.nsiabanque.ci/investisseurs/nos-publications/rapports-annuels/',
        ),
    ),
    'ONTC': CompanySourceProfile(
        symbol='ONTC',
        sika_market_code='ONTBF.bf',
        richbourse_symbol='ONTBF',
        website_url='https://www.onatel.bf/',
        investor_relations_url='https://www.onatel.bf/',
    ),
    'ORAC': CompanySourceProfile(
        symbol='ORAC',
        sika_market_code='ORAC.ci',
        richbourse_symbol='ORAC',
        website_url='https://www.orange.ci/',
        investor_relations_url='https://www.orange.ci/fr/communique-de-presse.html',
    ),
    'PALC': CompanySourceProfile(
        symbol='PALC',
        sika_market_code='PALC.ci',
        richbourse_symbol='PALC',
        website_url='https://palmci.ci/',
        investor_relations_url='https://palmci.ci/publications/rapports/',
        extra_document_urls=(
            'https://palmci.ci/publications/communiques/',
            'https://palmci.ci/publications/actualites/',
        ),
    ),
    'SAFC': CompanySourceProfile(
        symbol='SAFC',
        sika_market_code='SAFC.ci',
        richbourse_symbol='SAFC',
        website_url='https://www.alios-finance.com/',
        investor_relations_url='https://www.alios-finance.com/site/fr/espace-actionnaires-et-investisseurs.47.html',
    ),
    'SDCC': CompanySourceProfile(
        symbol='SDCC',
        sika_market_code='SDCC.ci',
        richbourse_symbol='SDCC',
        website_url='https://www.sodeci.ci/',
        investor_relations_url='https://www.sodeci.ci/',
        extra_document_urls=(
            'https://www.sodeci.ci/publications/SODECI_RAPPORT_DE_GESTION_2024/',
            'https://www.sodeci.ci/publications/rapport_de_gestion_2023/',
            'https://www.sodeci.ci/publications/rapport_de_gestion_2022/',
        ),
    ),
    'SDSC': CompanySourceProfile(
        symbol='SDSC',
        sika_market_code='SDSC.ci',
        richbourse_symbol='SDSC',
        website_url='https://www.aglgroup.com/',
        investor_relations_url='https://www.aglgroup.com/',
    ),
    'SGBC': CompanySourceProfile(
        symbol='SGBC',
        sika_market_code='SGBC.ci',
        richbourse_symbol='SGBC',
        website_url='https://societegenerale.ci/fr/',
        investor_relations_url='https://societegenerale.ci/fr/',
    ),
    'SHEC': CompanySourceProfile(
        symbol='SHEC',
        sika_market_code='SHEC.ci',
        richbourse_symbol='SHEC',
    ),
    'SIBC': CompanySourceProfile(
        symbol='SIBC',
        sika_market_code='SIBC.ci',
        richbourse_symbol='SIBC',
        website_url='https://sib.ci/',
        investor_relations_url='https://sib.ci/telechargement/',
    ),
    'SNTS': CompanySourceProfile(
        symbol='SNTS',
        sika_market_code='SNTS.sn',
        richbourse_symbol='SNTS',
        website_url='https://sonatel.sn/',
        investor_relations_url='https://sonatel.sn/',
    ),
    'SPHC': CompanySourceProfile(
        symbol='SPHC',
        sika_market_code='SPHC.ci',
        richbourse_symbol='SPHC',
        website_url='https://www.saph.ci/',
        investor_relations_url='https://www.saph.ci/',
    ),
    'STBC': CompanySourceProfile(
        symbol='STBC',
        sika_market_code='STBC.ci',
        richbourse_symbol='STBC',
    ),
    'TTLC': CompanySourceProfile(
        symbol='TTLC',
        sika_market_code='TTLC.ci',
        richbourse_symbol='TTLC',
        website_url='https://totalenergies.ci/',
        investor_relations_url='https://totalenergies.ci/espace-actionnaires/informations-reglementees',
        extra_document_urls=(
            'https://totalenergies.ci/espace-actionnaires/assemblees-generales-dactionnaires',
        ),
    ),
}


def get_company_source_profile(symbol: str) -> CompanySourceProfile:
    normalized = symbol.strip().upper()
    return COMPANY_SOURCE_PROFILES.get(
        normalized,
        CompanySourceProfile(
            symbol=normalized,
            richbourse_symbol=normalized,
        ),
    )
