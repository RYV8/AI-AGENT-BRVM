from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.ingestion.types import AliasRecord, DividendRecord, FinancialPeriodRecord, FinancialStatementLineRecord


SONATEL_REPORT_URL = 'https://sonatel.sn/wp-content/uploads/2025/04/SONATEL_RA-2024_A4-Digital.pdf'
SONATEL_REPORT_TITLE = 'Rapport Annuel Groupe Sonatel 2024'
SONATEL_SYMBOL = 'SNTS'

SIB_REPORT_URL = 'https://sib.ci/wp-content/uploads/2025/05/SIB-Rapport-2023-v.1.1-NUM.pdf'
SIB_REPORT_TITLE = 'SIB-Rapport-2023'
SIB_SYMBOL = 'SIBC'

NSIA_BANK_REPORT_URL = 'https://www.nsiabanque.ci/wp-content/uploads/2025/03/Resultats-financiers-2024-NSIA-Banque-CI.pdf'
NSIA_BANK_REPORT_TITLE = 'Resultats financiers 2024 NSIA Banque CI'
NSIA_BANK_SYMBOL = 'NSBC'

SGBC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/07-02-2025-societe-generale-ci-rapport-dactivites-annuel-exercice-2024'
SGBC_REPORT_TITLE = 'Societe Generale CI Rapport d activites annuel exercice 2024'
SGBC_SYMBOL = 'SGBC'

ETIT_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/28-03-2025-eti-tg-etats-financiers-exercice-2024'
ETIT_REPORT_TITLE = 'ETI TG Etats financiers exercice 2024'
ETIT_SYMBOL = 'ETIT'

BICC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/17-04-2026-bici-ci-etats-financiers-exercice-2025'
BICC_REPORT_TITLE = 'BICI CI Etats financiers exercice 2025'
BICC_SYMBOL = 'BICC'

STBC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/07-07-2025-sitab-ci-etats-financiers-individuels-syscohada-annule-remplace-le-precedent'
STBC_REPORT_TITLE = 'SITAB CI Etats financiers individuels SYSCOHADA exercice 2024'
STBC_SYMBOL = 'STBC'

SHEC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/16-05-2025-vivo-energy-ci-etats-financiers-2024-et-rapport-dactivites-du-1er-trimestre-2025'
SHEC_REPORT_TITLE = 'Vivo Energy Cote d Ivoire Etats financiers 2024 et rapport d activites du 1er trimestre 2025'
SHEC_SYMBOL = 'SHEC'

CFAC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/16-05-2025-cfao-motors-ci-etats-financiers-exercice-2024'
CFAC_REPORT_TITLE = 'CFAO Mobility Cote d Ivoire Etats financiers exercice 2024'
CFAC_SYMBOL = 'CFAC'

CIEC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/30-04-2025-cie-ci-etats-financiers-norme-syscohada-exercice-2024'
CIEC_REPORT_TITLE = 'CIE CI Etats financiers Norme SYSCOHADA exercice 2024'
CIEC_SYMBOL = 'CIEC'

SDCC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/30-04-2024-sodeci-etats-financiers-individuel-et-consolide-exercice-2023'
SDCC_REPORT_TITLE = 'SODECI : Etats Financiers Individuel et consolidé - Exercice 2023'
SDCC_SYMBOL = 'SDCC'
SDCC_DIVIDEND_NOTICE_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/12-08-2024-sode-ci-paiement-de-dividendes-exercice-2023'
SDCC_DIVIDEND_NOTICE_TITLE = 'SODE CI : Paiement de dividendes - Exercice 2023'
SDCC_DIVIDEND_NOTICE_DATE = date(2024, 8, 12)

PALC_REPORT_URL = 'https://palmci.ci/pdf/rapports/ra-palmci-2024.pdf'
PALC_REPORT_TITLE = 'Rapport Annuel PALMCI 2024'
PALC_SYMBOL = 'PALC'

SAFC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/03-07-2025-safca-ci-rapport-dactivites-4e-trimestre-2024'
SAFC_REPORT_TITLE = 'SAFCA CI Rapport d activites 4e trimestre 2024'
SAFC_SYMBOL = 'SAFC'

ONTC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/18-07-2025-onatel-bf-rapport-annuel-de-gestion-exercice-2024'
ONTC_REPORT_TITLE = 'ONATEL BF Rapport annuel de gestion exercice 2024'
ONTC_SYMBOL = 'ONTC'

ORAC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/21-02-2025-orange-ci-etats-financiers-exercice-2024'
ORAC_REPORT_TITLE = 'ORANGE CI Etats financiers exercice 2024'
ORAC_SYMBOL = 'ORAC'

TTLC_REPORT_URL = 'https://evp-totalenergies-dam-prod-secured-cdn.wedia-group.com/medias/20250602-0843-6a11bf48-e0ae-4bb0-80e7-103b4809c3eb/pdf_output.pdf'
TTLC_REPORT_TITLE = 'TotalEnergies Marketing Cote d Ivoire Etats financiers provisoires au 31 decembre 2024'
TTLC_SYMBOL = 'TTLC'

SPHC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/18-03-2026-saph-ci-etats-financiers-syscohada-exercice-2025'
SPHC_REPORT_TITLE = 'SAPH CI Etats financiers SYSCOHADA exercice 2025'
SPHC_SYMBOL = 'SPHC'
SPHC_DIVIDEND_NOTICE_URL = 'https://www.africabourse.com/uploads/resourceDoc/c4f1cc139afec8b9ea5160e1930fac01.pdf'
SPHC_DIVIDEND_NOTICE_TITLE = 'BRVM - Paiement de dividendes - Exercice 2024 - SAPH CI'
SPHC_DIVIDEND_NOTICE_DATE = date(2025, 7, 3)

BOA_BRVM_BANK_REPORT_URLS: dict[str, str] = {
    'BOAB': 'https://www.boabenin.com/wp-content/uploads/2023/04/Communique-de-presse-BRVM-2023-ok-300323.pdf',
    'BOAC': 'https://boacoteivoire.com/wp-content/uploads/2023/04/Communique-de-presse-BRVM-2023-ok-300323.pdf',
    'BOAN': 'https://www.boaniger.com/wp-content/uploads/2023/04/Communique-de-presse-BRVM-2023-ok-300323.pdf',
}
BOA_BRVM_BANK_REPORT_TITLES: dict[str, str] = {
    'BOAB': 'Communique de presse BRVM 2023 BOA Benin',
    'BOAC': 'Communique de presse BRVM 2023 BOA Cote d Ivoire',
    'BOAN': 'Communique de presse BRVM 2023 BOA Niger',
}
BOA_BRVM_BANK_ROW_LABELS: dict[str, str] = {
    'BOAB': 'BOA BENIN',
    'BOAC': 'BOA COTE D IVOIRE',
    'BOAN': 'BOA NIGER',
}
BOA_BRVM24_REPORT_URLS: dict[str, str] = {
    'BOAB': 'https://www.boabenin.com/wp-content/uploads/2025/05/BRVM24_Benin.pdf',
    'BOAC': 'https://boacoteivoire.com/wp-content/uploads/2025/05/BRVM2024_CoteIvoire.pdf',
    'BOAN': 'https://www.boaniger.com/wp-content/uploads/2025/05/BRVM2024_Niger.pdf',
}
BOA_BRVM24_REPORT_TITLES: dict[str, str] = {
    'BOAB': 'Presentation BRVM24 BOA Benin',
    'BOAC': 'Presentation BRVM24 BOA Cote d Ivoire',
    'BOAN': 'Presentation BRVM24 BOA Niger',
}

COMPANY_ALIAS_OVERRIDES: dict[str, tuple[str, ...]] = {
    'BICC': ('BICICI', 'BICI CI', 'Banque Internationale pour le Commerce et l Industrie de la Cote d Ivoire'),
    'BOAB': ('Bank Of Africa Benin', 'BOA Benin SA'),
    'BOAC': ('Bank Of Africa Cote d Ivoire', 'BOA Cote d Ivoire SA'),
    'BOAN': ('Bank Of Africa Niger', 'BOA Niger SA'),
    'CFAC': ('CFAO Motors Cote d Ivoire', 'CFAO Motors CI SA'),
    'CIEC': ('Compagnie Ivoirienne d Electricite',),
    'ETIT': ('Ecobank Transnational Incorporated', 'ETI'),
    'NSBC': ('NSIA Banque', 'NSIA Banque Cote d Ivoire'),
    'ONTC': ('ONATEL', 'ONATEL BF', 'ONATEL Burkina Faso'),
    'ORAC': ('Orange Cote d Ivoire',),
    'PALC': ('PALMCI', 'Palmci SA'),
    'SAFC': (
        'SAFCA SA',
        'SAFCA CI',
        'Societe Africaine de Credit Automobile',
        'Alios Finance CI',
        'Alios Finance Cote d Ivoire',
    ),
    'SDCC': ('SODECI', 'Societe de Distribution d Eau de la Cote d Ivoire', 'SODE CI'),
    'SDSC': (
        'Africa Global Logistics Cote d Ivoire',
        'AGL CI',
        'Bollore Africa Logistics CI',
        'Bollore Transport & Logistics Cote d Ivoire',
        'BOLLORE - AGL',
    ),
    'SGBC': ('SGBCI', 'Societe Generale de Banques en Cote d Ivoire', 'Societe Generale Cote d Ivoire'),
    'SHEC': ('Shell Cote d Ivoire', 'Shell CI', 'Vivo Energy CI', 'Vivo Energy Cote d Ivoire'),
    'SIBC': ('SIB', 'Societe Ivoirienne de Banque'),
    'SNTS': ('Sonatel SA', 'Sonatel Senegal'),
    'SPHC': ('SAPH', 'Societe Africaine de Plantations d Heveas'),
    'STBC': ('SITAB', 'Societe Ivoirienne de Tabacs'),
    'TTLC': ('TotalEnergies CI', 'TotalEnergies Marketing Cote d Ivoire'),
}


def _ascii_text(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    ascii_only = ''.join(character for character in normalized if not unicodedata.combining(character))
    ascii_only = ascii_only.replace('’', "'").replace('‘', "'")
    return ascii_only.replace('–', '-').replace('\u2014', '-')


def _normalize_text(value: str) -> str:
    ascii_only = _ascii_text(value)
    ascii_only = re.sub(r'\s+', ' ', ascii_only).strip()
    return ascii_only


def normalize_alias_value(value: str) -> str:
    ascii_only = _normalize_text(value).upper()
    ascii_only = re.sub(r'[^A-Z0-9]+', ' ', ascii_only)
    return re.sub(r'\s+', ' ', ascii_only).strip()


def build_company_alias_records(
    company_symbol: str,
    company_name: str,
    source_domain: str,
    *,
    extra_aliases: tuple[str, ...] = (),
    notes: str | None = None,
) -> list[AliasRecord]:
    candidates = [company_symbol, company_name]
    clean_name = re.sub(r'\s+', ' ', company_name).strip()

    if clean_name.endswith(' CI'):
        base = clean_name[:-3].strip()
        candidates.append(f'{base} Cote d Ivoire')
    if "Cote d'Ivoire" in clean_name:
        candidates.append(clean_name.replace("Cote d'Ivoire", 'CI'))
        candidates.append(clean_name.replace("Cote d'Ivoire", 'Cote d Ivoire'))
    if clean_name.startswith('Societe '):
        candidates.append(clean_name.replace('Societe ', 'Societe ', 1))

    candidates.extend(extra_aliases)

    deduped: list[str] = []
    seen: set[str] = set()
    for alias_value in candidates:
        value = re.sub(r'\s+', ' ', alias_value).strip()
        if not value:
            continue
        key = normalize_alias_value(value)
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(value)

    return [
        AliasRecord(
            company_symbol=company_symbol,
            alias_value=alias_value,
            normalized_value=normalize_alias_value(alias_value),
            alias_type='name',
            source_domain=source_domain,
            notes=notes,
        )
        for alias_value in deduped
    ]


def _find_index(lines: list[str], needle: str, *, start: int = 0) -> int:
    target = normalize_alias_value(needle)
    for index in range(start, len(lines)):
        if target in normalize_alias_value(lines[index]):
            return index
    raise ValueError(f'Unable to find marker: {needle}')


def _find_last_index(lines: list[str], needle: str, *, start: int = 0) -> int:
    target = normalize_alias_value(needle)
    for index in range(len(lines) - 1, start - 1, -1):
        if target in normalize_alias_value(lines[index]):
            return index
    raise ValueError(f'Unable to find marker: {needle}')


def _parse_decimal_token(raw_value: str) -> Decimal | None:
    value = raw_value.strip().replace(' ', ' ')
    if not value:
        return None
    if re.search(r'[A-Za-z]', value):
        return None

    negative = value.startswith('(') and value.endswith(')')
    value = value.strip('()')
    if value.endswith('%'):
        value = value[:-1]
    value = value.replace(' ', '')

    if '.' in value and ',' in value:
        value = value.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'-?\d{1,3}(?:\.\d{3})+', value):
        value = value.replace('.', '')
    else:
        value = value.replace(',', '.')

    if not re.fullmatch(r'-?\d+(?:\.\d+)?', value):
        return None

    try:
        parsed = Decimal(value)
    except InvalidOperation:
        return None

    if negative:
        parsed = -parsed
    return parsed


_DECIMAL_TOKEN_PATTERN = re.compile(
    r'\(?-?\s*(?:\d{1,3}(?:[ .]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)(?:%)?\)?(?=(?:\s{2,}|$))'
)
_VARIATION_ROW_TAIL_PATTERN = re.compile(
    r'(-?(?:\d{1,3}(?:[ .]\d{3})+|\d+(?:[.,]\d+)?))\s+'
    r'(-?(?:\d{1,3}(?:[ .]\d{3})+|\d+(?:[.,]\d+)?))\s+'
    r'(-?(?:\d{1,3}(?:[ .]\d{3})+|\d+(?:[.,]\d+)?))\s+'
    r'(-?\d+(?:[.,]\d+)?)%'
)


def _extract_decimal_values_from_text(value: str) -> list[Decimal]:
    values: list[Decimal] = []
    for raw_value in _DECIMAL_TOKEN_PATTERN.findall(value):
        parsed = _parse_decimal_token(raw_value)
        if parsed is None:
            continue
        values.append(parsed)
    return values


def _repair_spaced_numeric_line(value: str) -> str:
    repaired = _ascii_text(value)
    for _ in range(4):
        repaired = re.sub(r'(?<=\d) (?=\d)', '', repaired)
        repaired = re.sub(r'(?<=\d) (?=\.)', '', repaired)
        repaired = re.sub(r'(?<=\d) (?=,)', '', repaired)
        repaired = re.sub(r'(?<=,) (?=\d)', '', repaired)
        repaired = re.sub(r'(?<=\.) (?=\d)', '', repaired)
    return repaired


def _collect_years(lines: list[str], *, start_index: int, count: int) -> list[int]:
    years: list[int] = []
    for raw_line in lines[start_index + 1 :]:
        value = raw_line.strip()
        year_match = re.search(r'((?:19|20)\d{2})$', value)
        if year_match is None:
            continue
        if not re.fullmatch(r'(?:\d{1,2}/\d{1,2}/)?(?:19|20)\d{2}', value):
            continue
        years.append(int(year_match.group(1)))
        if len(years) == count:
            return years
    raise ValueError(f'Unable to extract {count} years from section starting at index {start_index}')


def _collect_decimal_values(
    lines: list[str],
    *,
    start_index: int,
    count: int,
    skip_note_tokens: bool = False,
) -> list[Decimal]:
    values: list[Decimal] = []
    for raw_line in lines[start_index + 1 :]:
        stripped = raw_line.strip()
        if not stripped:
            continue
        if skip_note_tokens and re.fullmatch(r'\d+\.\d+', stripped):
            continue
        parsed = _parse_decimal_token(stripped)
        if parsed is None:
            continue
        values.append(parsed)
        if len(values) == count:
            return values
    raise ValueError(f'Unable to extract {count} decimal values from section starting at index {start_index}')


def _search_decimal_token(value: str, pattern: str) -> Decimal:
    match = re.search(pattern, value, flags=re.IGNORECASE)
    if match is None:
        raise ValueError(f'Unable to extract value using pattern: {pattern}')

    parsed = _parse_decimal_token(match.group(1))
    if parsed is None:
        raise ValueError(f'Unable to parse decimal value from: {match.group(1)!r}')
    return parsed


def _extract_decimal_values_from_row(lines: list[str], *, label: str, count: int) -> list[Decimal]:
    ascii_label = _ascii_text(label).upper()
    label_tokens = re.findall(r'[A-Z0-9]+', ascii_label)
    if not label_tokens:
        raise ValueError(f'Unable to build row label pattern for: {label}')

    label_pattern = re.compile(r'\b' + r'[^A-Z0-9]+'.join(re.escape(token) for token in label_tokens) + r'\b')

    for raw_line in lines:
        ascii_line = _repair_spaced_numeric_line(raw_line).upper()
        label_match = label_pattern.search(ascii_line)
        if label_match is None:
            continue

        tail = ascii_line[label_match.end() :]
        values = _extract_decimal_values_from_text(tail)
        if len(values) >= count:
            return values[:count]

    raise ValueError(f'Unable to extract {count} decimal values for row: {label}')


def _extract_decimal_values_from_row_indexes(
    lines: list[str],
    *,
    label: str,
    indexes: tuple[int, ...],
) -> list[Decimal]:
    if not indexes:
        raise ValueError('At least one index must be provided')

    values = _extract_decimal_values_from_row(lines, label=label, count=max(indexes) + 1)
    return [values[index] for index in indexes]


def _extract_decimal_values_from_variation_row(
    lines: list[str],
    *,
    label: str,
    count: int,
    section_marker: str | None = None,
) -> list[Decimal]:
    if count <= 0:
        raise ValueError('count must be positive')

    ascii_label = _ascii_text(label).upper()
    label_tokens = re.findall(r'[A-Z0-9]+', ascii_label)
    if not label_tokens:
        raise ValueError(f'Unable to build row label pattern for: {label}')

    label_pattern = re.compile(r'\b' + r'[^A-Z0-9]+'.join(re.escape(token) for token in label_tokens) + r'\b')
    start_index = _find_index(lines, section_marker) if section_marker else 0

    for raw_line in lines[start_index + 1 :]:
        repaired_line = _repair_spaced_numeric_line(_ascii_text(raw_line))
        repaired_line = re.sub(r'(?<!\d)-\s+(?=\d)', '-', repaired_line)
        ascii_line = repaired_line.upper()
        label_match = label_pattern.search(ascii_line)
        if label_match is None:
            continue

        tail = ascii_line[label_match.end() :]
        row_match = _VARIATION_ROW_TAIL_PATTERN.search(tail)
        if row_match is not None:
            values: list[Decimal] = []
            for raw_value in row_match.groups()[:count]:
                parsed = _parse_decimal_token(raw_value)
                if parsed is None:
                    raise ValueError(f'Unable to parse variation row value for {label}: {raw_value!r}')
                values.append(parsed)
            return values

        fallback_values = _extract_decimal_values_from_text(tail)
        if len(fallback_values) >= count:
            return fallback_values[:count]

        raise ValueError(f'Unable to extract {count} decimal values from variation row: {label}')

    raise ValueError(f'Unable to find variation row: {label}')


def _extract_decimal_values_from_section_row(
    lines: list[str],
    *,
    section_marker: str,
    row_label: str,
    count: int,
) -> list[Decimal]:
    section_index = _find_index(lines, section_marker)
    normalized_row_label = normalize_alias_value(row_label)

    for raw_line in lines[section_index + 1 :]:
        if normalized_row_label not in normalize_alias_value(raw_line):
            continue

        values = _extract_decimal_values_from_text(_repair_spaced_numeric_line(raw_line).upper())
        if len(values) >= count:
            return values[:count]

        raise ValueError(f'Unable to extract {count} decimal values for row {row_label} in section {section_marker}')

    raise ValueError(f'Unable to find row {row_label} in section {section_marker}')


def _extract_decimal_values_from_visual_pair(
    lines: list[str],
    *,
    left_label: str,
    right_label: str,
) -> tuple[list[Decimal], list[Decimal]]:
    normalized_left_label = normalize_alias_value(left_label)
    normalized_right_label = normalize_alias_value(right_label)

    label_index = -1
    for index, raw_line in enumerate(lines):
        normalized_line = normalize_alias_value(raw_line)
        if normalized_left_label in normalized_line and normalized_right_label in normalized_line:
            label_index = index
            break

    if label_index < 0:
        raise ValueError(f'Unable to find visual pair labels: {left_label} / {right_label}')

    year_columns: list[int] = []
    last_year_index: int | None = None
    year_pattern = re.compile(r'\b(?:19|20)\d{2}\b')
    for index in range(label_index + 1, len(lines)):
        line_year_matches = list(year_pattern.finditer(lines[index]))
        if not line_year_matches:
            continue

        year_columns.extend(match.start() for match in line_year_matches)
        last_year_index = index
        if len(year_columns) >= 4:
            year_columns = year_columns[:4]
            break

    if len(year_columns) < 4 or last_year_index is None:
        raise ValueError(f'Unable to locate the four year columns for visual pair: {left_label} / {right_label}')

    candidates: list[tuple[int, int, Decimal]] = []
    for raw_line in lines[label_index + 1 : last_year_index]:
        if year_pattern.search(raw_line):
            continue
        for match in _DECIMAL_TOKEN_PATTERN.finditer(raw_line):
            raw_value = match.group(0)
            if '%' in raw_value:
                continue

            parsed = _parse_decimal_token(raw_value)
            if parsed is None or abs(parsed) < Decimal('1000'):
                continue

            visual_start = match.start() + (len(raw_value) - len(raw_value.lstrip()))
            candidates.append((visual_start, match.end(), parsed))

    if len(candidates) < 4:
        raise ValueError(f'Unable to extract four numeric candidates for visual pair: {left_label} / {right_label}')

    assignments: dict[int, tuple[int, int, Decimal]] = {}
    used_candidates: set[int] = set()
    distances: list[tuple[int, int, int]] = []
    for slot_index, year_column in enumerate(year_columns):
        for candidate_index, candidate in enumerate(candidates):
            distances.append((abs(candidate[0] - year_column), slot_index, candidate_index))

    for _, slot_index, candidate_index in sorted(distances):
        if slot_index in assignments or candidate_index in used_candidates:
            continue
        assignments[slot_index] = candidates[candidate_index]
        used_candidates.add(candidate_index)
        if len(assignments) == 4:
            break

    if len(assignments) < 4:
        raise ValueError(f'Unable to align numeric candidates with year columns for visual pair: {left_label} / {right_label}')

    ordered_values = [assignments[index][2] for index in range(4)]
    return ordered_values[:2], ordered_values[2:]


def _parse_numeric_date(value: str) -> date | None:
    month_lookup = {
        '1': 1,
        '01': 1,
        'jan': 1,
        'janv': 1,
        'janvier': 1,
        '2': 2,
        '02': 2,
        'fev': 2,
        'fevr': 2,
        'fevrier': 2,
        '3': 3,
        '03': 3,
        'mar': 3,
        'mars': 3,
        '4': 4,
        '04': 4,
        'avr': 4,
        'avril': 4,
        '5': 5,
        '05': 5,
        'mai': 5,
        '6': 6,
        '06': 6,
        'jun': 6,
        'juin': 6,
        '7': 7,
        '07': 7,
        'jul': 7,
        'juil': 7,
        'juillet': 7,
        '8': 8,
        '08': 8,
        'aou': 8,
        'aout': 8,
        '9': 9,
        '09': 9,
        'sep': 9,
        'sept': 9,
        'septembre': 9,
        '10': 10,
        'oct': 10,
        'octobre': 10,
        '11': 11,
        'nov': 11,
        'novembre': 11,
        '12': 12,
        'dec': 12,
        'decembre': 12,
    }

    cleaned_value = _normalize_text(value).lower().replace('.', ' ')
    compact_value = re.sub(r'[\s\-/]+', '', cleaned_value)
    compact_match = re.fullmatch(r'(?P<day>\d{1,2})(?P<month>[a-z]+)(?P<year>\d{2,4})', compact_value)
    if compact_match is not None:
        day_value = int(compact_match.group('day'))
        month_value = month_lookup.get(compact_match.group('month'))
        year_value = int(compact_match.group('year'))
        if year_value < 100:
            year_value += 2000
        if month_value is not None:
            try:
                return date(year_value, month_value, day_value)
            except ValueError:
                return None

    parts = [part for part in re.split(r'[\s\-/]+', cleaned_value) if part]
    if len(parts) != 3:
        return None

    day_value, month_value, year_value = parts
    month = month_lookup.get(month_value)
    if month is None:
        return None

    try:
        year = int(year_value)
        if year < 100:
            year += 2000
        return date(year, month, int(day_value))
    except ValueError:
        return None


def _build_notice_dividend_record(
    *,
    company_symbol: str,
    company_aliases: tuple[str, ...],
    fiscal_year: int,
    notice_text: str,
    source_domain: str,
    notes: str,
    source_document_title: str | None = None,
    source_document_url: str | None = None,
) -> DividendRecord:
    lines = [line.rstrip() for line in notice_text.splitlines()]
    normalized_aliases = [normalize_alias_value(alias) for alias in company_aliases if alias.strip()]
    if not normalized_aliases:
        raise ValueError('At least one company alias must be provided for dividend notice extraction')

    notice_patterns = (
        (
            re.compile(
                r'Paiement de dividendes(?:\s+de)?\s+([0-9][0-9 .,]*)\s*F\s*CFA(?:\s+net)?\s+par action.*?'
                r'(?:le\s*)?((?:\d{1,2}(?:[\/\- ]\d{1,2})[\/\- ]\d{2,4})|(?:\d{1,2}\s*[a-z]+\s*\d{2,4}))',
                flags=re.IGNORECASE | re.DOTALL,
            ),
            1,
            2,
        ),
        (
            re.compile(
                r'mettra\s+en\s+paiement,?\s*(?:le\s+)?((?:\d{1,2}(?:[\/\- ]\d{1,2})[\/\- ]\d{2,4})|(?:\d{1,2}\s*[a-z]+\s*\d{2,4}))\s*,?\s*son\s+dividende(?:\s+annuel)?\s+de\s+([0-9][0-9 .,]*)\s*F\s*CFA(?:\s+net)?\s+par action',
                flags=re.IGNORECASE | re.DOTALL,
            ),
            2,
            1,
        ),
    )
    fallback_patterns = (
        (
            re.compile(
                r'paiement[^0-9]{0,30}((?:\d{1,2}(?:[\/\- ]\d{1,2})[\/\- ]\d{2,4})|(?:\d{1,2}\s*[a-z]+\s*\d{2,4}))'
                r'.{0,120}?dividende(?:\s+annuel)?[^0-9]{0,40}([0-9][0-9 .,]*)\s*F\s*CFA',
                flags=re.IGNORECASE | re.DOTALL,
            ),
            2,
            1,
        ),
        (
            re.compile(
                r'dividende(?:\s+annuel)?[^0-9]{0,40}([0-9][0-9 .,]*)\s*F\s*CFA'
                r'.{0,120}?paiement[^0-9]{0,30}((?:\d{1,2}(?:[\/\- ]\d{1,2})[\/\- ]\d{2,4})|(?:\d{1,2}\s*[a-z]+\s*\d{2,4}))',
                flags=re.IGNORECASE | re.DOTALL,
            ),
            1,
            2,
        ),
    )

    for index, raw_line in enumerate(lines):
        window = raw_line
        if index + 1 < len(lines):
            window = f'{window} {lines[index + 1]}'

        normalized_window = normalize_alias_value(window)
        if not any(alias in normalized_window for alias in normalized_aliases):
            continue

        normalized_window = _normalize_text(window)
        notice_match = None
        amount_group_index = 1
        date_group_index = 2
        for pattern, candidate_amount_group_index, candidate_date_group_index in notice_patterns:
            notice_match = pattern.search(normalized_window)
            if notice_match is not None:
                amount_group_index = candidate_amount_group_index
                date_group_index = candidate_date_group_index
                break
        if notice_match is None:
            for pattern, candidate_amount_group_index, candidate_date_group_index in fallback_patterns:
                notice_match = pattern.search(normalized_window)
                if notice_match is not None:
                    amount_group_index = candidate_amount_group_index
                    date_group_index = candidate_date_group_index
                    break
        if notice_match is None:
            continue

        dividend_per_share = _parse_decimal_token(notice_match.group(amount_group_index))
        if dividend_per_share is None:
            raise ValueError(f'Unable to parse dividend amount for notice window: {window!r}')

        payment_date = _parse_numeric_date(notice_match.group(date_group_index))
        if payment_date is None:
            raise ValueError(f'Unable to parse dividend payment date for notice window: {window!r}')

        return DividendRecord(
            company_symbol=company_symbol,
            fiscal_year=fiscal_year,
            dividend_per_share=dividend_per_share,
            source_domain=source_domain,
            dividend_type='final',
            payment_date=payment_date,
            source_document_url=source_document_url,
            source_document_title=source_document_title,
            source_document_date=payment_date,
            quality_flag='reported',
            notes=notes,
        )

    raise ValueError(f'Unable to extract dividend notice record for {company_symbol}')



def _build_zero_dividend_record(
    *,
    company_symbol: str,
    fiscal_year: int,
    source_domain: str,
    notes: str,
    source_document_title: str | None = None,
    source_document_url: str | None = None,
    source_document_date: date | None = None,
    quality_flag: str = 'no_dividend_reported',
) -> DividendRecord:
    return DividendRecord(
        company_symbol=company_symbol,
        fiscal_year=fiscal_year,
        dividend_per_share=Decimal('0'),
        source_domain=source_domain,
        gross_amount_total=Decimal('0'),
        payout_ratio=0.0,
        source_document_url=source_document_url,
        source_document_title=source_document_title,
        source_document_date=source_document_date,
        quality_flag=quality_flag,
        notes=notes,
    )

def build_sonatel_reference_records(
    report_text: str,
    *,
    report_url: str = SONATEL_REPORT_URL,
    report_title: str = SONATEL_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]

    dividend_section_index = _find_index(lines, 'Politique de dividende')
    years = _collect_years(lines, start_index=_find_index(lines, 'Exercices', start=dividend_section_index), count=11)
    gross_dividends = _collect_decimal_values(lines, start_index=_find_index(lines, 'Dividende', start=dividend_section_index), count=len(years))
    net_dividends = _collect_decimal_values(lines, start_index=_find_index(lines, 'Dividende net', start=dividend_section_index), count=len(years))
    payout_ratios = _collect_decimal_values(lines, start_index=_find_index(lines, 'Taux de distribution', start=dividend_section_index), count=len(years))

    table_section_index = _find_index(lines, 'Compte de resultat consolide')
    table_years = [2024, 2023, 2022]
    statement_rows = {
        'revenue': ('Chiffre d affaires', _collect_decimal_values(lines, start_index=_find_index(lines, 'Chiffre d affaires', start=table_section_index), count=3, skip_note_tokens=True)),
        'operating_income': ('Resultat d exploitation', _collect_decimal_values(lines, start_index=_find_index(lines, 'Resultat d exploitation', start=table_section_index), count=3, skip_note_tokens=True)),
        'net_income_total': ('Resultat net de l ensemble consolide', _collect_decimal_values(lines, start_index=_find_index(lines, 'Resultat net de l ensemble consolide', start=table_section_index), count=3, skip_note_tokens=True)),
        'net_income_parent': ('Resultat net attribuable aux proprietaires de la maison mere', _collect_decimal_values(lines, start_index=_find_index(lines, 'Resultat net attribuable aux proprietaires de la maison mere', start=table_section_index), count=3, skip_note_tokens=True)),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []
    dividends: list[DividendRecord] = []

    for fiscal_year in sorted(table_years):
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SONATEL_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='IFRS',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.35,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SONATEL_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                },
            )
        )

    for line_code, (line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(table_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SONATEL_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type='income_statement',
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    for fiscal_year, gross_amount_billion, dividend_per_share, payout_ratio in zip(years, gross_dividends, net_dividends, payout_ratios):
        dividends.append(
            DividendRecord(
                company_symbol=SONATEL_SYMBOL,
                fiscal_year=fiscal_year,
                dividend_per_share=dividend_per_share,
                source_domain='emitteurs',
                gross_amount_total=gross_amount_billion * Decimal('1000000000'),
                payout_ratio=float(payout_ratio / Decimal('100')),
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                quality_flag='reported',
                notes='Extracted from the official Sonatel dividend policy table.',
            )
        )

    return periods, financial_lines, dividends


def build_sib_reference_records(
    report_text: str,
    *,
    report_url: str = SIB_REPORT_URL,
    report_title: str = SIB_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]

    balance_section_index = _find_index(lines, 'DONNEES (EN MILLIARDS DE FCFA)')
    income_section_index = _find_index(lines, 'DONNEES (EN MILLIARDS DE FCFA)', start=balance_section_index + 1)

    balance_years = _collect_years(lines, start_index=balance_section_index, count=2)
    income_years = _collect_years(lines, start_index=income_section_index, count=2)
    if balance_years != income_years:
        raise ValueError('SIB balance sheet and income statement year columns do not match')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total bilan',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'TOTAL BILAN', start=balance_section_index), count=2),
        ),
        'customer_loans': (
            'balance_sheet',
            'Credits a la clientele',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'CREDITS A LA CLIENTELE', start=balance_section_index), count=2),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Depots de la clientele',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'DEPOTS DE LA CLIENTELE', start=balance_section_index), count=2),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'CAPITAUX PROPRES', start=balance_section_index), count=2),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'PRODUIT NET BANCAIRE', start=income_section_index), count=2),
        ),
        'general_expenses': (
            'income_statement',
            'Frais generaux',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'FRAIS GENERAUX', start=income_section_index), count=2),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'RESULTAT BRUT D EXPLOITATION', start=income_section_index), count=2),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'COUT DU RISQUE', start=income_section_index), count=2),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'RESULTAT D EXPLOITATION', start=income_section_index), count=2),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat avant impots',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'RESULTAT AVANT IMPOTS', start=income_section_index), count=2),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            _collect_decimal_values(lines, start_index=_find_index(lines, 'RESULTAT NET', start=income_section_index), count=2),
        ),
    }

    normalized_text = _normalize_text(report_text)
    payout_ratio = _search_decimal_token(
        normalized_text,
        r'Payout \(taux de distribution de dividendes\)\s*:\s*([0-9]+(?:[.,][0-9]+)?)%',
    )
    gross_amount_total = _search_decimal_token(
        normalized_text,
        r'dividendes, la somme de\s+([0-9 ]+)',
    )
    dividend_per_share = _search_decimal_token(
        normalized_text,
        r'dividende de\s+([0-9 ]+)\s+XOF bruts par action',
    )

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []
    dividends: list[DividendRecord] = []

    for fiscal_year in balance_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SIB_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='IFRS',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.55,
                quality_flag='reported' if fiscal_year == 2023 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SIB_SYMBOL,
                    'comparative_value': fiscal_year != 2023,
                    'statement_unit': 'billion_xof',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(balance_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SIB_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2023 else 'reported_comparative',
                )
            )

    dividends.append(
        DividendRecord(
            company_symbol=SIB_SYMBOL,
            fiscal_year=2023,
            dividend_per_share=dividend_per_share,
            source_domain='emitteurs',
            gross_amount_total=gross_amount_total,
            payout_ratio=float(payout_ratio / Decimal('100')),
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='reported',
            notes='Extracted from the official SIB 2023 reference document key-figures tables and AGM resolutions.',
        )
    )

    return periods, financial_lines, dividends


def build_nsia_banque_reference_records(
    report_text: str,
    *,
    report_url: str = NSIA_BANK_REPORT_URL,
    report_title: str = NSIA_BANK_REPORT_TITLE,
    publication_date: date,
    dividend_notice_text: str | None = None,
    dividend_notice_title: str | None = None,
    dividend_notice_url: str | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total de l actif',
            _extract_decimal_values_from_row(lines, label="TOTAL DE L'ACTIF", count=2),
        ),
        'customer_loans': (
            'balance_sheet',
            'Creances sur la clientele',
            _extract_decimal_values_from_row(lines, label='Creances sur la clientele', count=2),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Dettes a l egard de la clientele',
            _extract_decimal_values_from_row(lines, label="Dettes a l'egard de la clientele", count=2),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres et ressources assimilees',
            _extract_decimal_values_from_row(lines, label='Capitaux propres et ressources assimilees', count=2),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            _extract_decimal_values_from_row(lines, label='Produit Net Bancaire', count=2),
        ),
        'operating_expenses': (
            'income_statement',
            'Charges generales d exploitation',
            _extract_decimal_values_from_row(lines, label="Charges generales d'exploitation", count=2),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            _extract_decimal_values_from_row(lines, label="Resultat Brut d'Exploitation", count=2),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque',
            _extract_decimal_values_from_row(lines, label='Cout du risque', count=2),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            _extract_decimal_values_from_row(lines, label="Resultat d'exploitation", count=2),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat avant impot',
            _extract_decimal_values_from_row(lines, label='Resultat avant impot', count=2),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            _extract_decimal_values_from_row(lines, label='Resultat Net', count=2),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=NSIA_BANK_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.5,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': NSIA_BANK_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=NSIA_BANK_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    if dividend_notice_text:
        dividends.append(
            _build_notice_dividend_record(
                company_symbol=NSIA_BANK_SYMBOL,
                company_aliases=(NSIA_BANK_SYMBOL, 'NSIA BANQUE CI', 'NSIA BANQUE COTE D IVOIRE'),
                fiscal_year=2024,
                notice_text=dividend_notice_text,
                source_domain='africabourse.com',
                source_document_title=dividend_notice_title,
                source_document_url=dividend_notice_url,
                notes='BRVM notice states 759,2612 F CFA per action.',
            )
        )

    return periods, financial_lines, dividends



def build_sgbc_reference_records(
    report_text: str,
    *,
    report_url: str = SGBC_REPORT_URL,
    report_title: str = SGBC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total bilan',
            _extract_decimal_values_from_row(lines, label='TOTAL', count=2),
        ),
        'customer_loans': (
            'balance_sheet',
            'Creances sur la clientele',
            _extract_decimal_values_from_row(lines, label='Creances sur la clientele', count=2),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Depots de la clientele',
            _extract_decimal_values_from_row(lines, label="Dettes a l'egard de la clientele", count=2),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres et ressources assimilees',
            _extract_decimal_values_from_row(lines, label='Capitaux propres et ressources assimilees', count=2),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            _extract_decimal_values_from_row(lines, label='Produit Net Bancaire', count=2),
        ),
        'general_expenses': (
            'income_statement',
            'Frais generaux',
            _extract_decimal_values_from_row(lines, label='Frais Generaux', count=2),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            _extract_decimal_values_from_row(lines, label='Resultat brut d exploitation', count=2),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque',
            _extract_decimal_values_from_row(lines, label='Cout du risque', count=2),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            _extract_decimal_values_from_row(lines, label='Resultat d exploitation', count=2),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat avant impot',
            _extract_decimal_values_from_row(lines, label='Resultat avant impot', count=2),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            _extract_decimal_values_from_row(lines, label='Resultat net', count=2),
        ),
    }

    dividend_per_share_values = _extract_decimal_values_from_row(
        lines,
        label='Dividende brut par actions (en FCFA)',
        count=2,
    )
    gross_amount_total = _extract_decimal_values_from_row(
        lines,
        label='Dividendes bruts aux actionnaires',
        count=1,
    )[0]
    payout_ratio = _extract_decimal_values_from_row(lines, label='Taux de distribution', count=1)[0]

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SGBC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.55,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SGBC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_annual_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SGBC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=SGBC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share_values[-1],
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            payout_ratio=float(payout_ratio / Decimal('100')),
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='reported',
            notes='Extracted from the RichBourse-hosted Societe Generale CI 2024 annual activity report.',
        )
    ]

    return periods, financial_lines, dividends


def build_etit_reference_records(
    report_text: str,
    *,
    report_url: str = ETIT_REPORT_URL,
    report_title: str = ETIT_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    statement_rows = {
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            _extract_decimal_values_from_row_indexes(lines, label='Produit net bancaire', indexes=(3, 1)),
        ),
        'operating_expenses': (
            'income_statement',
            'Charges d exploitation',
            _extract_decimal_values_from_row_indexes(lines, label="Charges d'exploitation", indexes=(3, 1)),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            _extract_decimal_values_from_row_indexes(lines, label="Resultat brut d'exploitation", indexes=(3, 1)),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            _extract_decimal_values_from_row_indexes(lines, label="Resultat d'exploitation", indexes=(3, 1)),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat avant impots',
            _extract_decimal_values_from_row_indexes(lines, label='Resultat avant impots', indexes=(3, 1)),
        ),
        'net_income': (
            'income_statement',
            'Resultat net consolide',
            _extract_decimal_values_from_row_indexes(lines, label='Resultat net consolide', indexes=(3, 1)),
        ),
        'total_assets': (
            'balance_sheet',
            'Total du bilan',
            _extract_decimal_values_from_row_indexes(lines, label='Total Actif', indexes=(3, 1)),
        ),
        'customer_loans': (
            'balance_sheet',
            'Credits a la clientele',
            _extract_decimal_values_from_row_indexes(lines, label='Prets et creances sur la clientele', indexes=(3, 1)),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Depots de la clientele',
            _extract_decimal_values_from_row_indexes(lines, label='Depots de la clientele', indexes=(3, 1)),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres',
            _extract_decimal_values_from_row_indexes(lines, label='Total capitaux propres', indexes=(3, 1)),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=ETIT_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='IFRS',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.5,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': ETIT_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_summary_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=ETIT_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        _build_zero_dividend_record(
            company_symbol=ETIT_SYMBOL,
            fiscal_year=2024,
            source_domain='richbourse.com',
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='no_dividend_reported',
            notes='Official ETIT 2024 materials transfer the net result to retained earnings, so the dividend is recorded as zero.',
        )
    ]

    return periods, financial_lines, dividends

def build_boa_brvm24_reference_records(
    report_text: str,
    *,
    company_symbol: str,
    publication_date: date,
    report_url: str | None = None,
    report_title: str | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    normalized_symbol = company_symbol.strip().upper()
    if normalized_symbol not in BOA_BRVM24_REPORT_URLS:
        raise ValueError(f'Unsupported BOA BRVM24 bank symbol: {company_symbol}')

    resolved_report_url = report_url or BOA_BRVM24_REPORT_URLS[normalized_symbol]
    resolved_report_title = report_title or BOA_BRVM24_REPORT_TITLES[normalized_symbol]
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def parse_french_date_string(value: str | None) -> date | None:
        if not value:
            return None

        normalized_value = _normalize_text(value).lower()
        match = re.search(r'(\d{1,2})\s+([a-z]+)\s+(\d{4})', normalized_value)
        if match is None:
            return None

        month_lookup = {
            'janvier': 1,
            'fevrier': 2,
            'mars': 3,
            'avril': 4,
            'mai': 5,
            'juin': 6,
            'juillet': 7,
            'aout': 8,
            'septembre': 9,
            'octobre': 10,
            'novembre': 11,
            'decembre': 12,
        }
        month = month_lookup.get(match.group(2))
        if month is None:
            return None

        try:
            return date(int(match.group(3)), month, int(match.group(1)))
        except ValueError:
            return None

    def extract_section_values(
        *,
        section_marker: str,
        label: str,
        count: int,
        fallback_start_label: str | None = None,
    ) -> list[Decimal]:
        section_index = _find_index(lines, section_marker)
        scoped_lines = lines[section_index + 1 :]
        try:
            return _extract_decimal_values_from_row(scoped_lines, label=label, count=count)
        except ValueError as error:
            normalized_fallback_label = normalize_alias_value(fallback_start_label or label)
            for start_index, raw_line in enumerate(scoped_lines):
                if normalized_fallback_label not in normalize_alias_value(raw_line):
                    continue

                values: list[Decimal] = []
                for candidate_line in scoped_lines[start_index + 1 : start_index + 5]:
                    values.extend(_extract_decimal_values_from_text(_ascii_text(candidate_line).upper()))
                    if len(values) >= count:
                        return values[:count]

            raise error

    def extract_section_indexed_values(
        *,
        section_marker: str,
        label: str,
        indexes: tuple[int, ...],
        fallback_start_label: str | None = None,
    ) -> list[Decimal]:
        if not indexes:
            raise ValueError('At least one index must be provided')
        values = extract_section_values(
            section_marker=section_marker,
            label=label,
            count=max(indexes) + 1,
            fallback_start_label=fallback_start_label,
        )
        return [values[index] for index in indexes]

    def extract_indicator_pair_values(
        *,
        left_label: str,
        right_label: str,
        left_fallback_label: str | None = None,
        right_fallback_label: str | None = None,
    ) -> tuple[list[Decimal], list[Decimal]]:
        try:
            return _extract_decimal_values_from_visual_pair(
                lines,
                left_label=left_label,
                right_label=right_label,
            )
        except ValueError:
            return (
                _extract_decimal_values_from_row(lines, label=left_fallback_label or left_label, count=2),
                _extract_decimal_values_from_row(lines, label=right_fallback_label or right_label, count=2),
            )

    total_assets_values, net_banking_income_card_values = extract_indicator_pair_values(
        left_label='TOTAL BILAN',
        right_label='PRODUIT NET BANCAIRE',
    )
    equity_values, net_income_card_values = extract_indicator_pair_values(
        left_label='FONDS PROPRES',
        right_label='RESULTAT NET',
    )

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total bilan',
            total_assets_values,
        ),
        'equity': (
            'balance_sheet',
            'Fonds propres',
            equity_values,
        ),
        'customer_deposits': (
            'balance_sheet',
            'Depots clientele',
            extract_section_values(section_marker='Performances commerciales', label='Depots', count=2),
        ),
        'customer_loans': (
            'balance_sheet',
            'Credits clientele',
            extract_section_values(section_marker='Performances commerciales', label='Credits', count=2),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            net_banking_income_card_values,
        ),
        'general_expenses': (
            'income_statement',
            'Charges generales d exploitation',
            extract_section_values(
                section_marker='Performances financieres',
                label="Charges generales d'exploitation",
                count=2,
                fallback_start_label='Charges generales',
            ),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            extract_section_values(section_marker='Performances financieres', label='Resultat Brut d Exploitation', count=2),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque net de reprises',
            extract_section_values(
                section_marker='Performances financieres',
                label='Cout du risque net de reprises',
                count=2,
                fallback_start_label='Cout du risque net de reprises',
            ),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            net_income_card_values,
        ),
    }

    dividend_per_share_values = extract_section_indexed_values(
        section_marker='Principaux indicateurs boursiers',
        label='DPA - Dividende brut / action (XOF)',
        indexes=(0, 1),
    )
    payout_ratio_values = extract_section_indexed_values(
        section_marker='Principaux indicateurs boursiers',
        label='Payout Ratio',
        indexes=(0, 1),
    )

    normalized_text = _normalize_text(report_text)
    declaration_date_match = re.search(r'AGO DU\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})', normalized_text, flags=re.IGNORECASE)
    payment_date_match = re.search(r'MISE EN PAIEMENT A PARTIR DU\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})', normalized_text, flags=re.IGNORECASE)
    gross_amount_match = re.search(
        r'DE\s+([0-9][0-9 .,:,-]*)\s+(MILLIARDS?|MILLIONS?)\s+FCFA\s*\(([0-9][0-9 .,]*)\s+XOF PAR ACTION\)',
        normalized_text,
        flags=re.IGNORECASE,
    )

    def parse_gross_amount_total(match: re.Match[str] | None) -> Decimal | None:
        if match is None:
            return None

        gross_amount_value = _parse_decimal_token(match.group(1).replace(':', ''))
        if gross_amount_value is None:
            return None

        multiplier = Decimal('1000000000') if match.group(2).lower().startswith('milliard') else Decimal('1000000')
        return (gross_amount_value * multiplier).quantize(Decimal('1'))

    declaration_date_2024 = parse_french_date_string(declaration_date_match.group(1)) if declaration_date_match else None
    payment_date_2024 = parse_french_date_string(payment_date_match.group(1)) if payment_date_match else None
    gross_amount_total_2024 = parse_gross_amount_total(gross_amount_match)
    if gross_amount_total_2024 is None:
        amount_pattern = re.compile(
            r'([0-9][0-9 .,:,-]*)\s+(MILLIARDS?|MILLIONS?)\s+FCFA\s*\(([0-9][0-9 .,]*)\s+XOF PAR ACTION\)',
            flags=re.IGNORECASE,
        )
        for index, raw_line in enumerate(lines):
            if 'AGO' not in normalize_alias_value(raw_line):
                continue

            for candidate_line in lines[index : index + 4]:
                line_match = amount_pattern.search(_normalize_text(candidate_line))
                gross_amount_total_2024 = parse_gross_amount_total(line_match)
                if gross_amount_total_2024 is not None:
                    break

            if gross_amount_total_2024 is not None:
                break

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []
    dividends: list[DividendRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=normalized_symbol,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                source_document_url=resolved_report_url,
                source_document_title=resolved_report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.45,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': normalized_symbol,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'brvm24_investor_presentation',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=normalized_symbol,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=resolved_report_url,
                    source_document_title=resolved_report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    for fiscal_year, dividend_per_share, payout_ratio in zip(fiscal_years, dividend_per_share_values, payout_ratio_values):
        dividends.append(
            DividendRecord(
                company_symbol=normalized_symbol,
                fiscal_year=fiscal_year,
                dividend_per_share=dividend_per_share,
                source_domain='emitteurs',
                gross_amount_total=gross_amount_total_2024 if fiscal_year == 2024 else None,
                payout_ratio=float(payout_ratio / Decimal('100')),
                declaration_date=declaration_date_2024 if fiscal_year == 2024 else None,
                payment_date=payment_date_2024 if fiscal_year == 2024 else None,
                source_document_url=resolved_report_url,
                source_document_title=resolved_report_title,
                source_document_date=publication_date,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                notes='Extracted from the BOA BRVM24 investor presentation.',
            )
        )

    return periods, financial_lines, dividends


def build_bicc_reference_records(
    report_text: str,
    *,
    report_url: str = BICC_REPORT_URL,
    report_title: str = BICC_REPORT_TITLE,
    publication_date: date,
    dividend_notice_text: str | None = None,
    dividend_notice_title: str | None = None,
    dividend_notice_url: str | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2024, 2025]

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total de l actif',
            _extract_decimal_values_from_row(lines, label="TOTAL DE L'ACTIF", count=2),
        ),
        'customer_loans': (
            'balance_sheet',
            'Creances sur la clientele',
            _extract_decimal_values_from_row(lines, label='CREANCES SUR LA CLIENTELE', count=2),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Dettes a l egard de la clientele',
            _extract_decimal_values_from_row(lines, label="DETTES A L'EGARD DE LA CLIENTELE", count=2),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres et ressources assimilees',
            _extract_decimal_values_from_row(lines, label='CAPITAUX PROPRES ET RESSOURCES ASSIMILEES', count=2),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            _extract_decimal_values_from_row(lines, label='PRODUIT NET BANCAIRE', count=2),
        ),
        'operating_expenses': (
            'income_statement',
            'Charges generales d exploitation',
            _extract_decimal_values_from_row(lines, label="CHARGES GENERALES D'EXPLOITATION", count=2),
        ),
        'gross_operating_income': (
            'income_statement',
            'Resultat brut d exploitation',
            _extract_decimal_values_from_row(lines, label="RESULTAT BRUT D'EXPLOITATION", count=2),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque',
            _extract_decimal_values_from_row(lines, label='COUT DU RISQUE', count=2),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            _extract_decimal_values_from_row(lines, label="RESULTAT D'EXPLOITATION", count=2),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat avant impot',
            _extract_decimal_values_from_row(lines, label='RESULTAT AVANT IMPOT', count=2),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            _extract_decimal_values_from_row(lines, label='RESULTAT NET', count=2),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=BICC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.55,
                quality_flag='reported' if fiscal_year == 2025 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': BICC_SYMBOL,
                    'comparative_value': fiscal_year != 2025,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=BICC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2025 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    if dividend_notice_text:
        dividends.append(
            _build_notice_dividend_record(
                company_symbol=BICC_SYMBOL,
                company_aliases=(BICC_SYMBOL, 'BICI CI', 'BICICI'),
                fiscal_year=2024,
                notice_text=dividend_notice_text,
                source_domain='africabourse.com',
                source_document_title=dividend_notice_title,
                source_document_url=dividend_notice_url,
                notes='BRVM notice states 944 F CFA per action.',
            )
        )

    return periods, financial_lines, dividends


def build_safc_reference_records(
    report_text: str,
    *,
    report_url: str = SAFC_REPORT_URL,
    report_title: str = SAFC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_comparative_values(*, section_marker: str, label: str) -> list[Decimal]:
        return list(
            reversed(
                _extract_decimal_values_from_variation_row(
                    lines,
                    section_marker=section_marker,
                    label=label,
                    count=2,
                )
            )
        )

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_comparative_values(section_marker='Postes - Actif', label='Total Actif'),
        ),
        'customer_loans': (
            'balance_sheet',
            'Operations avec la clientele',
            extract_comparative_values(section_marker='Postes - Actif', label='Operations avec la clientele'),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Operations avec la clientele',
            extract_comparative_values(section_marker='Postes - Passif', label='Operations avec la clientele'),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres et ressources assimilees',
            extract_comparative_values(
                section_marker='Postes - Passif',
                label='Capitaux propres et ressources assimilees',
            ),
        ),
        'net_banking_income': (
            'income_statement',
            'Produit net bancaire',
            extract_comparative_values(section_marker='Postes - Compte de Resultat', label='Produit Net Bancaire'),
        ),
        'cost_of_risk': (
            'income_statement',
            'Cout du risque',
            extract_comparative_values(section_marker='Postes - Compte de Resultat', label='Cout du Risque'),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_comparative_values(section_marker='Postes - Compte de Resultat', label='Resultat Net'),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SAFC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.35,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SAFC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_year_end_activity_report',
                    'reporting_entity': 'Alios Finance Cote d Ivoire',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SAFC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        _build_zero_dividend_record(
            company_symbol=SAFC_SYMBOL,
            fiscal_year=2024,
            source_domain='richbourse.com',
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='no_dividend_inferred',
            notes='No dividend distribution is documented in the official 2024 SAFCA materials, so the dividend is recorded as zero.',
        )
    ]

    return periods, financial_lines, dividends

def build_stbc_reference_records(
    report_text: str,
    *,
    report_url: str = STBC_REPORT_URL,
    report_title: str = STBC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_comparative_values(label: str) -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row(lines, label=label, count=2)))

    def extract_revenue_values() -> list[Decimal]:
        pattern = re.compile(
            r'Ventes de marchandises\s+([0-9]{1,3}(?: [0-9]{3}){3})\s+([0-9]{1,3}(?: [0-9]{3}){3})\s+Achats de marchandises',
            flags=re.IGNORECASE,
        )
        for raw_line in lines:
            if 'VENTES DE MARCHANDISES' not in normalize_alias_value(raw_line):
                continue
            match = pattern.search(_ascii_text(raw_line))
            if match is None:
                continue
            values = [_parse_decimal_token(match.group(2)), _parse_decimal_token(match.group(1))]
            if all(value is not None for value in values):
                return [value for value in values if value is not None]
        raise ValueError('Unable to extract revenue values for STBC reference report')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_comparative_values('Total Actif'),
        ),
        'revenue': (
            'income_statement',
            'Ventes de marchandises',
            extract_revenue_values(),
        ),
        'gross_operating_income': (
            'income_statement',
            'Excedent Brut d Exploitation',
            extract_comparative_values("Excédent Brut d'Exploitation"),
        ),
        'operating_income': (
            'income_statement',
            'Resultat d exploitation',
            extract_comparative_values("Résultat d'Exploitation"),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat des activites ordinaires',
            extract_comparative_values('Résultat Activités Ordinaires'),
        ),
        'net_income': (
            'income_statement',
            'Benefice net',
            extract_comparative_values('Bénéfice net'),
        ),
    }

    gross_amount_total = _extract_decimal_values_from_row(lines, label='Dividendes aux actionnaires F.CFA', count=1)[0]
    dividend_per_share = _search_decimal_token(
        _normalize_text(report_text),
        r'dividende brut propose est de\s*([0-9][0-9 .,]*)\s*FCFA',
    )

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=STBC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.4,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': STBC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'xof',
                    'extraction_scope': 'secondary_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=STBC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=STBC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share,
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='reported',
            notes='Extracted from the RichBourse-hosted SITAB CI 2024 individual OHADA financial statements.',
        )
    ]

    return periods, financial_lines, dividends


def build_shec_reference_records(
    report_text: str,
    *,
    report_url: str = SHEC_REPORT_URL,
    report_title: str = SHEC_REPORT_TITLE,
    publication_date: date,
    dividend_notice_texts: dict[int, str] | None = None,
    dividend_notice_titles: dict[int, str] | None = None,
    dividend_notice_urls: dict[int, str] | None = None,
    dividend_notice_dates: dict[int, date] | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_comparative_values(label: str) -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row(lines, label=label, count=2)))

    def extract_total_assets_values() -> list[Decimal]:
        pattern = re.compile(
            r'TOTAL ACTIF\s+([0-9]{1,3}(?: [0-9]{3}){3})\s+([0-9]{1,3}(?: [0-9]{3}){3})\s+TOTAL PASSIF',
            flags=re.IGNORECASE,
        )
        for raw_line in lines:
            match = pattern.search(_ascii_text(raw_line))
            if match is None:
                continue
            values = [_parse_decimal_token(match.group(2)), _parse_decimal_token(match.group(1))]
            if all(value is not None for value in values):
                return [value for value in values if value is not None]
        raise ValueError('Unable to extract total assets values for SHEC reference report')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_total_assets_values(),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_comparative_values("Chiffre d'affaires"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_comparative_values("Résultat d'exploitation"),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_comparative_values('RESULTAT NET'),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SHEC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.25,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SHEC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'xof',
                    'extraction_scope': 'secondary_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SHEC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    if dividend_notice_texts:
        net_income_by_year = {year: amount for year, amount in zip(fiscal_years, statement_rows['net_income'][2])}
        for fiscal_year in sorted(dividend_notice_texts):
            notice_text = dividend_notice_texts[fiscal_year]
            normalized_notice = _normalize_text(notice_text)
            gross_amount_match = re.search(
                r'Dotation de dividende(?:\s+\(b\))?\s*([\-\(]?[0-9][0-9 .]*)',
                normalized_notice,
                flags=re.IGNORECASE,
            )
            if gross_amount_match is None:
                gross_amount_match = re.search(
                    r'affect(?:er|ation)(?:\s+en)? dividende(?:\s+FCFA)?\s+([0-9][0-9 .]*)\s*,?\s*soit\s+un montant de\s+([0-9][0-9 .,]*)\s*FCFA brut par action',
                    normalized_notice,
                    flags=re.IGNORECASE | re.DOTALL,
                )
            per_share_match = re.search(
                r'([0-9][0-9 .,]*)\s*FCFA\s+brut par action',
                normalized_notice,
                flags=re.IGNORECASE,
            )
            if gross_amount_match is None or per_share_match is None:
                raise ValueError(f'Unable to extract SHEC dividend values for fiscal year {fiscal_year}')

            gross_amount_total = _parse_decimal_token(gross_amount_match.group(1))
            dividend_per_share = _parse_decimal_token(per_share_match.group(1))
            if gross_amount_total is None or dividend_per_share is None:
                raise ValueError(f'Unable to parse SHEC dividend values for fiscal year {fiscal_year}')

            dividends.append(
                DividendRecord(
                    company_symbol=SHEC_SYMBOL,
                    fiscal_year=fiscal_year,
                    dividend_per_share=dividend_per_share,
                    source_domain='richbourse.com',
                    gross_amount_total=abs(gross_amount_total),
                    payout_ratio=float(abs(gross_amount_total) / net_income_by_year[fiscal_year])
                    if net_income_by_year[fiscal_year] != 0
                    else None,
                    source_document_url=dividend_notice_urls.get(fiscal_year) if dividend_notice_urls else None,
                    source_document_title=dividend_notice_titles.get(fiscal_year) if dividend_notice_titles else None,
                    source_document_date=dividend_notice_dates.get(fiscal_year) if dividend_notice_dates else publication_date,
                    quality_flag='reported',
                    notes='Extracted from the official AG convocation resolution.',
                )
            )

    return periods, financial_lines, dividends

def build_cfac_reference_records(
    report_text: str,
    *,
    report_url: str = CFAC_REPORT_URL,
    report_title: str = CFAC_REPORT_TITLE,
    publication_date: date,
    dividend_notice_text: str | None = None,
    dividend_notice_title: str | None = None,
    dividend_notice_url: str | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_comparative_values(label: str) -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row(lines, label=label, count=2)))

    def extract_total_assets_values() -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row_indexes(lines, label='TOTAL GENERAL', indexes=(2, 3))))

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_total_assets_values(),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres et ressources assimilees',
            extract_comparative_values('TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES'),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_comparative_values("CHIFFRE D'AFFAIRES"),
        ),
        'gross_operating_income': (
            'income_statement',
            "Excedent brut d'exploitation",
            extract_comparative_values("EXCEDENT BRUT D'EXPLOITATION"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_comparative_values("RESULTAT D'EXPLOITATION"),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat des activites ordinaires',
            extract_comparative_values('RESULTAT DES ACTIVITES ORDINAIRES'),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_comparative_values('RESULTAT NET'),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=CFAC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.45,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': CFAC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'xof',
                    'extraction_scope': 'secondary_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=CFAC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    if dividend_notice_text:
        dividends.append(
            _build_notice_dividend_record(
                company_symbol=CFAC_SYMBOL,
                company_aliases=(CFAC_SYMBOL, 'CFAO MOTORS CI', 'CFAO MOTORS COTE D IVOIRE'),
                fiscal_year=2024,
                notice_text=dividend_notice_text,
                source_domain='africabourse.com',
                source_document_title=dividend_notice_title,
                source_document_url=dividend_notice_url,
                notes='BRVM notice states 8 F CFA per action.',
            )
        )

    return periods, financial_lines, dividends


def build_ciec_reference_records(
    report_text: str,
    *,
    report_url: str = CIEC_REPORT_URL,
    report_title: str = CIEC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]
    balance_section_index = _find_index(lines, 'BILAN CONSOLIDE AU 31 DECEMBRE 2024')
    income_section_index = _find_index(lines, 'COMPTE DE RESULTAT CONSOLIDE AU 31 DECEMBRE 2024')

    def extract_section_values(
        section_index: int,
        label: str,
        *,
        count: int = 2,
        exact_label: bool = False,
        take_last: bool = False,
    ) -> list[Decimal]:
        normalized_label = normalize_alias_value(label)
        exact_pattern = re.compile(rf'^{re.escape(normalized_label)}(?=\s+[-(0-9])') if exact_label else None
        for raw_line in lines[section_index + 1 :]:
            normalized_line = normalize_alias_value(raw_line)
            if exact_label:
                if exact_pattern is None or exact_pattern.search(normalized_line) is None:
                    continue
            elif normalized_label not in normalized_line:
                continue

            values = _extract_decimal_values_from_text(_ascii_text(raw_line).upper())
            if len(values) >= count:
                return values[-count:] if take_last else values[:count]

        raise ValueError(f'Unable to extract section values for {label}')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif consolide',
            list(reversed(extract_section_values(balance_section_index, 'Total actif', exact_label=True))),
        ),
        'equity': (
            'balance_sheet',
            'Total des capitaux propres',
            list(reversed(extract_section_values(balance_section_index, 'Total des capitaux propres', take_last=True))),
        ),
        'revenue': (
            'income_statement',
            'Produits des activites ordinaires',
            list(reversed(extract_section_values(income_section_index, 'Produits des activites ordinaires'))),
        ),
        'operating_income': (
            'income_statement',
            'Resultat operationnel',
            list(reversed(extract_section_values(income_section_index, 'Resultat operationnel', exact_label=True))),
        ),
        'net_income_parent': (
            'income_statement',
            'Resultat net part du groupe',
            list(reversed(extract_section_values(income_section_index, 'Resultat net - Part du groupe'))),
        ),
    }

    normalized_text = _normalize_text(report_text)
    approved_dividend_millions = _search_decimal_token(
        normalized_text,
        r'Affectation aux dividendes\s*\(C\)\s*([0-9 ]+)',
    )
    shares_outstanding = _extract_decimal_values_from_row(lines, label="Nombre d'actions en circulation", count=2)[0]
    legal_entity_net_income_millions = _search_decimal_token(
        normalized_text,
        r"Resultat net de l.?exercice\s*\(A\)\s*([0-9 ]+)",
    )

    gross_amount_total = (approved_dividend_millions * Decimal('1000000')).quantize(Decimal('1'))
    dividend_per_share = (gross_amount_total / shares_outstanding).quantize(Decimal('0.0001'))
    payout_ratio = float(approved_dividend_millions / legal_entity_net_income_millions) if legal_entity_net_income_millions != 0 else None

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=CIEC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='IFRS',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.48,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': CIEC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_consolidated_ifrs_section',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=CIEC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=CIEC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share,
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            payout_ratio=payout_ratio,
            declaration_date=publication_date,
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='derived_from_reported_amount',
            notes='Dividend per share derived from the approved distribution amount and 56,000,000 shares outstanding disclosed in the 2024 report.',
        )
    ]

    return periods, financial_lines, dividends


def build_sdcc_reference_records(
    report_text: str,
    *,
    report_url: str = SDCC_REPORT_URL,
    report_title: str = SDCC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2022, 2023]
    balance_section_index = _find_index(lines, 'BILAN ( en milliers de francs CFA)')
    income_section_index = _find_index(lines, 'COMPTE DE RESULTAT (en milliers de FCFA)', start=balance_section_index + 1)
    project_section_index = _find_index(lines, 'PROJET D AFFECTATION DU RESULTAT DE L EXERCICE', start=income_section_index + 1)
    balance_section_lines = lines[balance_section_index + 1 : income_section_index]
    income_section_lines = lines[income_section_index + 1 : project_section_index]
    project_section_lines = lines[project_section_index + 1 :]

    def extract_section_rows(section_lines: list[str], label: str | tuple[str, ...], *, count: int = 2) -> list[Decimal]:
        labels = (label,) if isinstance(label, str) else label
        for candidate_label in labels:
            try:
                return list(reversed(_extract_decimal_values_from_row(section_lines, label=candidate_label, count=count)))
            except ValueError:
                continue
        raise ValueError('Unable to extract {count} decimal values for any supported label in section')

    def extract_equity_values() -> list[Decimal]:
        capital_2022, capital_2023 = extract_section_rows(balance_section_lines, 'Capital')
        primes_2022, primes_2023 = extract_section_rows(balance_section_lines, 'Primes et reseives')
        result_2022, result_2023 = extract_section_rows(balance_section_lines, ("Résultat de l'exercioe", "Résultat de l'exercice"))
        other_2022, other_2023 = extract_section_rows(balance_section_lines, 'Autres capitaux propres')

        return [
            capital_2022 + primes_2022 + result_2022 + other_2022,
            capital_2023 + primes_2023 + result_2023 + other_2023,
        ]

    balance_rows = {
        'total_assets': ('balance_sheet', 'Total actif', extract_section_rows(balance_section_lines, 'Total actif')),
        'equity': ('balance_sheet', 'Total capitaux propres', extract_equity_values()),
    }
    income_rows = {
        'revenue': ('income_statement', "Chiffre d'affaires", extract_section_rows(income_section_lines, ("Chiffre d'affaires", 'Chiffre d affaires'))),
        'operating_income': (
            'income_statement',
            "Résultat d'exploitation",
            extract_section_rows(
                income_section_lines,
                (
                    "Résultat d'exeloitation",
                    "Résultat d'exploitation",
                    'Résultat opérationnel',
                    'Résultat opérationnel courant',
                    "Résultat oeératlonnel",
                ),
            ),
        ),
        'net_income': ('income_statement', 'Résultat net', extract_section_rows(income_section_lines, ('Résultat net', 'Résultat net de l exercice'))),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SDCC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='SYSCOHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.58,
                quality_flag='reported' if fiscal_year == 2023 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SDCC_SYMBOL,
                    'comparative_value': fiscal_year != 2023,
                    'statement_unit': 'thousand_xof',
                    'extraction_scope': 'syscohada_summary_from_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in {**balance_rows, **income_rows}.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SDCC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2023 else 'reported_comparative',
                )
            )

    gross_amount_total = _extract_decimal_values_from_row(project_section_lines, label='Dividendes', count=1)[0]
    net_income_2023 = _extract_decimal_values_from_row(
        project_section_lines,
        label="Résultat net de l'exercice",
        count=1,
    )[0]
    dividends = [
        DividendRecord(
            company_symbol=SDCC_SYMBOL,
            fiscal_year=2023,
            dividend_per_share=Decimal('1070'),
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            payout_ratio=float(gross_amount_total / net_income_2023),
            declaration_date=SDCC_DIVIDEND_NOTICE_DATE,
            source_document_url=SDCC_DIVIDEND_NOTICE_URL,
            source_document_title=SDCC_DIVIDEND_NOTICE_TITLE,
            source_document_date=SDCC_DIVIDEND_NOTICE_DATE,
            quality_flag='estimated_from_reported_amount',
            notes='Estimated from the reported total distribution amount; exact per-share text was not extractable from the stored PDF.',
        )
    ]

    return periods, financial_lines, dividends



def build_ttlc_reference_records(
    report_text: str,
    *,
    report_url: str = TTLC_REPORT_URL,
    report_title: str = TTLC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]
    income_section_index = _find_index(lines, 'COMPTE DE RESULTAT AU 31/12/2024')
    balance_section_index = _find_index(lines, 'BILAN AU 31/12/2024')
    project_section_index = _find_index(lines, 'PROJET D AFFECTATION', start=balance_section_index)

    income_section_lines = lines[income_section_index + 1 : balance_section_index]
    balance_section_lines = lines[balance_section_index + 1 : project_section_index]
    balance_search_lines = list(reversed(lines))
    project_section_lines = lines[project_section_index + 1 :]

    def extract_comparative_values(
        section_lines: list[str],
        label: str,
        *,
        exact_label: bool = False,
        exclude_labels: tuple[str, ...] = (),
    ) -> list[Decimal]:
        if exact_label:
            ascii_label = _ascii_text(label).upper()
            normalized_label = normalize_alias_value(label)
            excluded_patterns = tuple(normalize_alias_value(value) for value in exclude_labels)
            for raw_line in section_lines:
                repaired_line = _repair_spaced_numeric_line(raw_line).upper()
                normalized_line = normalize_alias_value(repaired_line)
                if normalized_label not in normalized_line:
                    continue
                if any(pattern in normalized_line for pattern in excluded_patterns):
                    continue

                label_index = repaired_line.rfind(ascii_label)
                if label_index < 0:
                    continue

                tail = repaired_line[label_index + len(ascii_label) :]
                values = _extract_decimal_values_from_text(tail)
                if len(values) >= 2:
                    return list(reversed(values[:2]))

            raise ValueError(f'Unable to extract exact comparative values for {label}')

        return list(reversed(_extract_decimal_values_from_row(section_lines, label=label, count=2)))

    statement_rows = {
        'intangible_assets': (
            'balance_sheet',
            'Immobilisations incorporelles',
            extract_comparative_values(balance_search_lines, 'Immobilisations incorporelles'),
        ),
        'tangible_assets': (
            'balance_sheet',
            'Immobilisations corporelles',
            extract_comparative_values(balance_search_lines, 'Immobilisations corporelles'),
        ),
        'financial_assets': (
            'balance_sheet',
            'Immobilisations financieres',
            extract_comparative_values(balance_search_lines, 'Immobilisations financieres'),
        ),
        'current_assets': (
            'balance_sheet',
            'Actif circulant',
            extract_comparative_values(balance_search_lines, 'Actif circulant'),
        ),
        'cash_assets': (
            'balance_sheet',
            'Tresorerie - Actif',
            extract_comparative_values(balance_search_lines, 'Tresorerie - Actif'),
        ),
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_comparative_values(balance_search_lines, 'Total Actif'),
        ),
        'equity': (
            'balance_sheet',
            'Capitaux propres',
            extract_comparative_values(balance_search_lines, 'Capitaux propres', exact_label=True, exclude_labels=('Autres capitaux propres',)),
        ),
        'total_liabilities': (
            'balance_sheet',
            'Total passif',
            extract_comparative_values(balance_search_lines, 'Total Passif'),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_comparative_values(income_section_lines, "Chiffre d'affaires"),
        ),
        'other_products': (
            'income_statement',
            'Autres produits',
            extract_comparative_values(income_section_lines, 'Autres produits'),
        ),
        'revenue_and_other_products': (
            'income_statement',
            "Chiffre d'affaires & Autres produits",
            extract_comparative_values(income_section_lines, "Chiffre d'affaires & Autres produits"),
        ),
        'value_added': (
            'income_statement',
            'Valeur Ajoutee',
            extract_comparative_values(income_section_lines, 'Valeur Ajoutee'),
        ),
        'gross_operating_income': (
            'income_statement',
            "Excedent brut d'exploitation",
            extract_comparative_values(income_section_lines, "Excedent brut d'exploitation"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_comparative_values(income_section_lines, "Resultat d'exploitation"),
        ),
        'financial_result': (
            'income_statement',
            'Resultat financier',
            extract_comparative_values(income_section_lines, 'Resultat financier'),
        ),
        'ordinary_activities_result': (
            'income_statement',
            'Resultat des activites ordinaires',
            extract_comparative_values(income_section_lines, 'Resultat des activites ordinaires'),
        ),
        'net_income': (
            'income_statement',
            'Benefice net',
            extract_comparative_values(income_section_lines, 'Benefice net'),
        ),
    }

    project_text = _normalize_text('\n'.join(project_section_lines))
    projected_dividend_millions = _search_decimal_token(
        project_text,
        r'Dividendes a distribuer\s*([0-9][0-9 \,\.\s]*)',
    )
    gross_amount_total = (projected_dividend_millions * Decimal('1000000')).quantize(Decimal('1'))
    # The report exposes the share capital in FCFA. The per-share value is derived
    # assuming the standard 1,000 FCFA nominal value used by the issuer.
    shares_outstanding = Decimal('3148080')
    dividend_per_share = (gross_amount_total / shares_outstanding).quantize(Decimal('0.0001'))
    net_income_2024_millions = statement_rows['net_income'][2][1]
    payout_ratio = float(projected_dividend_millions / net_income_2024_millions) if net_income_2024_millions != 0 else None

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=TTLC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.72,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': TTLC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'official_provisional_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=TTLC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=TTLC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share,
            source_domain='emitteurs',
            gross_amount_total=gross_amount_total,
            payout_ratio=payout_ratio,
            declaration_date=publication_date,
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='estimated_from_proposed_amount',
            notes='Derived from the proposed distribution amount in the official provisional 2024 results; per-share value assumes 3,148,080 shares outstanding from the reported share capital.',
        )
    ]

    return periods, financial_lines, dividends


def build_palc_reference_records(
    report_text: str,
    *,
    report_url: str = PALC_REPORT_URL,
    report_title: str = PALC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_comparative_values(label: str) -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row(lines, label=label, count=2)))

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_comparative_values('TOTAL ACTIF'),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres et ressources assimilees',
            extract_comparative_values('TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES'),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_comparative_values("CHIFFRE D'AFFAIRES"),
        ),
        'gross_operating_income': (
            'income_statement',
            "Excedent brut d'exploitation",
            extract_comparative_values("EXCEDENT BRUT D'EXPLOITATION"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_comparative_values("RESULTAT D'EXPLOITATION"),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat des activites ordinaires',
            extract_comparative_values('RESULTAT DES ACTIVITES ORDINAIRES'),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_comparative_values('RESULTAT NET'),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=PALC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.45,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': PALC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'xof',
                    'extraction_scope': 'official_annual_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=PALC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    allocation_section_index = None
    for allocation_marker in (
        'AFFECTATION DU RESULTAT DE L EXERCICE',
        'PROPOSITION D AFFECTATION DU RESULTAT',
        'NET RESULT ALLOCATION PROPOSAL REVISED SYSCOHADA',
    ):
        try:
            allocation_section_index = _find_last_index(lines, allocation_marker)
            break
        except ValueError:
            continue
    if allocation_section_index is None:
        allocation_section_index = max(len(lines) - 80, 0)
    allocation_section_text = _normalize_text('\n'.join(lines[allocation_section_index : allocation_section_index + 80]))
    dividend_match = re.search(
        r'brut de\s+([0-9][0-9 ]*)\s*F CFA,?\s+soit\s+([0-9][0-9 .,]*)\s*F CFA',
        allocation_section_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if dividend_match is None:
        dividend_match = re.search(
            r'distribute as dividends.*?XOF\s+([0-9][0-9 ]*)\s*\(([0-9][0-9 .,]*)\s*FCFA\s+gross\s+per\s+share\)',
            allocation_section_text,
            flags=re.IGNORECASE | re.DOTALL,
        )
    if dividend_match is not None:
        gross_amount_total = _parse_decimal_token(dividend_match.group(1))
        dividend_per_share = _parse_decimal_token(dividend_match.group(2))
        if gross_amount_total is None or dividend_per_share is None:
            raise ValueError('Unable to parse PALC dividend allocation values')

        net_income_2024 = statement_rows['net_income'][2][1]
        dividends.append(
            DividendRecord(
                company_symbol=PALC_SYMBOL,
                fiscal_year=2024,
                dividend_per_share=dividend_per_share,
                source_domain='emitteurs',
                gross_amount_total=gross_amount_total,
                payout_ratio=float(gross_amount_total / net_income_2024) if net_income_2024 != 0 else None,
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                quality_flag='reported',
                notes='Extracted from the 2024 allocation-of-result resolution in the annual report.',
            )
        )

    return periods, financial_lines, dividends


def build_ontc_reference_records(
    report_text: str,
    *,
    report_url: str = ONTC_REPORT_URL,
    report_title: str = ONTC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]
    financial_section_index = _find_index(lines, 'Donnees Financieres')

    def extract_financial_table_values(label: str) -> list[Decimal]:
        normalized_label = normalize_alias_value(label)
        for raw_line in lines[financial_section_index + 1 :]:
            if normalized_label not in normalize_alias_value(raw_line):
                continue

            values = _extract_decimal_values_from_text(_ascii_text(raw_line).upper())
            if len(values) >= 2:
                return values[:2]

        raise ValueError(f'Unable to extract financial table values for {label}')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            _extract_decimal_values_from_section_row(
                lines,
                section_marker='Synthese des masses du bilan au 31 decembre 2024',
                row_label='Total actif',
                count=2,
            ),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres et ressources assimilees',
            list(reversed(_extract_decimal_values_from_row(lines, label='TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES', count=2))),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_financial_table_values("Chiffre d'affaires"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_financial_table_values("Resultat d'exploitation"),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_financial_table_values('Resultat Net'),
        ),
    }

    normalized_text = _normalize_text(report_text)
    gross_amount_total = _search_decimal_token(
        normalized_text,
        r'Affectation aux Dividendes\s*:\s*([0-9 ]+)\s*FCFA',
    )
    dividend_per_share = _search_decimal_token(
        normalized_text,
        r'a raison de\s+([0-9][0-9 .,]*)\s*FCFA',
    )
    net_income_exact = _search_decimal_token(
        normalized_text,
        r'resultat net beneficiaire de\s+([0-9 ]+)\s*FCFA',
    )

    payment_date_match = re.search(
        r'mis en paiement a partir du\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})',
        normalized_text,
        flags=re.IGNORECASE,
    )
    net_dividend_match = re.search(
        r'dividende par action net de .*?IRCM ressort donc a\s+([0-9][0-9 .,]*)\s*FCFA',
        normalized_text,
        flags=re.IGNORECASE,
    )

    def parse_french_date_string(value: str | None) -> date | None:
        if not value:
            return None

        month_lookup = {
            'JANVIER': 1,
            'FEVRIER': 2,
            'MARS': 3,
            'AVRIL': 4,
            'MAI': 5,
            'JUIN': 6,
            'JUILLET': 7,
            'AOUT': 8,
            'SEPTEMBRE': 9,
            'OCTOBRE': 10,
            'NOVEMBRE': 11,
            'DECEMBRE': 12,
        }

        tokens = normalize_alias_value(value).split()
        if len(tokens) != 3:
            return None

        day_value, month_label, year_value = tokens
        month = month_lookup.get(month_label)
        if month is None:
            return None

        try:
            return date(int(year_value), month, int(day_value))
        except ValueError:
            return None

    payment_date = parse_french_date_string(payment_date_match.group(1)) if payment_date_match else None
    net_dividend_per_share = _parse_decimal_token(net_dividend_match.group(1)) if net_dividend_match else None
    payout_ratio = float(gross_amount_total / net_income_exact) if net_income_exact != 0 else None

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=ONTC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.42,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': ONTC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'secondary_annual_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=ONTC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=ONTC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share,
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            payout_ratio=payout_ratio,
            declaration_date=publication_date,
            payment_date=payment_date,
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='reported',
            notes=(
                'Gross dividend per share extracted from the AGM resolutions. '
                f'Net IRCM equivalent: {net_dividend_per_share} FCFA.' if net_dividend_per_share is not None else
                'Gross dividend per share extracted from the AGM resolutions.'
            ),
        )
    ]

    return periods, financial_lines, dividends


def build_orac_reference_records(
    report_text: str,
    *,
    report_url: str = ORAC_REPORT_URL,
    report_title: str = ORAC_REPORT_TITLE,
    publication_date: date,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2023, 2024]

    def extract_orac_values(label: str, *, exact_label: bool = False) -> list[Decimal]:
        normalized_label = normalize_alias_value(label)
        exact_pattern = re.compile(rf'^{re.escape(normalized_label)}(?=\s+[-(0-9])') if exact_label else None
        for raw_line in lines:
            repaired_line = _repair_spaced_numeric_line(raw_line)
            normalized_line = normalize_alias_value(repaired_line)
            if exact_label:
                if exact_pattern is None or exact_pattern.search(normalized_line) is None:
                    continue
            elif normalized_label not in normalized_line:
                continue

            values = _extract_decimal_values_from_text(_ascii_text(repaired_line).upper())
            if len(values) >= 2:
                return list(reversed(values[:2]))

        raise ValueError(f'Unable to extract Orange CI values for row: {label}')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_orac_values("Total de l'actif", exact_label=True),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres',
            extract_orac_values('Total capitaux propres', exact_label=True),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_orac_values("Chiffre d'affaires", exact_label=True),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_orac_values("Resultat d'exploitation", exact_label=True),
        ),
        'net_income_parent': (
            'income_statement',
            'Resultat net attribuable aux proprietaires de la maison mere',
            extract_orac_values('Resultat net attribuable aux proprietaires de la maison mere', exact_label=True),
        ),
    }

    normalized_text = _normalize_text(report_text)
    result_net_amount = _search_decimal_token(
        normalized_text,
        r'affecter integralement le resultat net dudit exercice en dividendes a hauteur de\s+([0-9 ]+)\s*FCFA',
    )
    gross_amount_total = _search_decimal_token(
        normalized_text,
        r'montant total des dividendes bruts.*?a\s+([0-9 ]+)\s*FCFA',
    )
    dividend_per_share = _search_decimal_token(
        normalized_text,
        r'fixe a\s+([0-9][0-9 .,]*)\s*FCFA le dividende brut revenant a chaque action',
    )

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=ORAC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='IFRS',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.5,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': ORAC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'billion_xof',
                    'extraction_scope': 'secondary_consolidated_ifrs_results_presentation',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=ORAC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    dividends = [
        DividendRecord(
            company_symbol=ORAC_SYMBOL,
            fiscal_year=2024,
            dividend_per_share=dividend_per_share,
            source_domain='richbourse.com',
            gross_amount_total=gross_amount_total,
            payout_ratio=float(gross_amount_total / result_net_amount) if result_net_amount != 0 else None,
            source_document_url=report_url,
            source_document_title=report_title,
            source_document_date=publication_date,
            quality_flag='reported',
            notes='Dividend resolution extracted from the 2024 Orange CI consolidated results presentation.',
        )
    ]

    return periods, financial_lines, dividends


def build_sphc_reference_records(
    report_text: str,
    *,
    report_url: str = SPHC_REPORT_URL,
    report_title: str = SPHC_REPORT_TITLE,
    publication_date: date,
    dividend_notice_text: str | None = None,
    dividend_notice_url: str = SPHC_DIVIDEND_NOTICE_URL,
    dividend_notice_title: str = SPHC_DIVIDEND_NOTICE_TITLE,
    dividend_notice_date: date | None = SPHC_DIVIDEND_NOTICE_DATE,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2024, 2025]

    def extract_comparative_values(label: str) -> list[Decimal]:
        return list(reversed(_extract_decimal_values_from_row(lines, label=label, count=2)))

    def extract_affectation_values(label: str) -> list[Decimal]:
        section_index = _find_index(lines, 'AFFECTATIONS')
        normalized_label = normalize_alias_value(label)
        for raw_line in lines[section_index + 1 :]:
            if normalized_label not in normalize_alias_value(raw_line):
                continue

            values = _extract_decimal_values_from_text(_ascii_text(raw_line).upper())
            if len(values) >= 2:
                return list(reversed(values[-2:]))

        raise ValueError(f'Unable to extract SAPH CI appropriation values for row: {label}')

    statement_rows = {
        'total_assets': (
            'balance_sheet',
            'Total actif',
            extract_comparative_values('TOTAL ACTIF'),
        ),
        'equity': (
            'balance_sheet',
            'Total capitaux propres et ressources assimilees',
            extract_comparative_values('CAPITAUX PROPRES ET RESSOURCES ASSIMILEES'),
        ),
        'revenue': (
            'income_statement',
            "Chiffre d'affaires",
            extract_comparative_values("CHIFFRE D'AFFAIRES"),
        ),
        'gross_operating_income': (
            'income_statement',
            "Excedent brut d'exploitation",
            extract_comparative_values("EXCEDENT BRUT D'EXPLOITATION"),
        ),
        'operating_income': (
            'income_statement',
            "Resultat d'exploitation",
            extract_comparative_values("RESULTAT D'EXPLOITATION"),
        ),
        'pre_tax_income': (
            'income_statement',
            'Resultat des activites ordinaires',
            extract_comparative_values('RESULTAT DES ACTIVITES ORDINAIRES'),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            extract_comparative_values('RESULTAT NET'),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SPHC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                accounting_standard='OHADA',
                source_document_url=report_url,
                source_document_title=report_title,
                source_document_date=publication_date,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.52,
                quality_flag='reported' if fiscal_year == 2025 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SPHC_SYMBOL,
                    'comparative_value': fiscal_year != 2025,
                    'statement_unit': 'xof',
                    'extraction_scope': 'secondary_financial_report',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SPHC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=report_url,
                    source_document_title=report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2025 else 'reported_comparative',
                )
            )

    dividends: list[DividendRecord] = []
    if dividend_notice_text:
        gross_amount_values = extract_affectation_values('Dividendes')
        gross_amount_total = gross_amount_values[0]
        net_income_2024 = statement_rows['net_income'][2][0]
        normalized_notice = _normalize_text(dividend_notice_text)
        dividend_per_share = _search_decimal_token(
            normalized_notice,
            r'Paiement de dividendes de\s+([0-9][0-9 .,]*)\s*F CFA par action',
        )
        payment_date_match = re.search(r'le\s+(\d{2}/\d{2}/\d{4})', normalized_notice, flags=re.IGNORECASE)
        payment_date = datetime.strptime(payment_date_match.group(1), '%d/%m/%Y').date() if payment_date_match else None

        dividends.append(
            DividendRecord(
                company_symbol=SPHC_SYMBOL,
                fiscal_year=2024,
                dividend_per_share=dividend_per_share,
                source_domain='africabourse.com',
                gross_amount_total=gross_amount_total,
                payout_ratio=float(gross_amount_total / net_income_2024) if net_income_2024 != 0 else None,
                payment_date=payment_date,
                source_document_url=dividend_notice_url,
                source_document_title=dividend_notice_title,
                source_document_date=dividend_notice_date,
                quality_flag='reported',
                notes='Gross dividend per share extracted from the BRVM bulletin and cross-checked against the 2025 SAPH CI appropriation table for FY 2024.',
            )
        )

    return periods, financial_lines, dividends


def build_boa_brvm_bank_reference_records(
    report_text: str,
    *,
    company_symbol: str,
    publication_date: date,
    report_url: str | None = None,
    report_title: str | None = None,
) -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord], list[DividendRecord]]:
    normalized_symbol = company_symbol.strip().upper()
    row_label = BOA_BRVM_BANK_ROW_LABELS.get(normalized_symbol)
    if row_label is None:
        raise ValueError(f'Unsupported BOA BRVM bank symbol: {company_symbol}')

    resolved_report_url = report_url or BOA_BRVM_BANK_REPORT_URLS[normalized_symbol]
    resolved_report_title = report_title or BOA_BRVM_BANK_REPORT_TITLES[normalized_symbol]
    lines = [line.rstrip() for line in report_text.splitlines()]
    fiscal_years = [2021, 2022]

    statement_rows = {
        'customer_loans': (
            'balance_sheet',
            'Credits a la clientele',
            _extract_decimal_values_from_section_row(
                lines,
                section_marker='Evolution des credits',
                row_label=row_label,
                count=2,
            ),
        ),
        'customer_deposits': (
            'balance_sheet',
            'Depots de la clientele',
            _extract_decimal_values_from_section_row(
                lines,
                section_marker='Evolution des depots',
                row_label=row_label,
                count=2,
            ),
        ),
        'cost_of_risk': (
            'income_statement',
            'Dotations nettes pour risques et charges',
            _extract_decimal_values_from_section_row(
                lines,
                section_marker='Evolution des dotations nettes pour risques et charges',
                row_label=row_label,
                count=2,
            ),
        ),
        'net_income': (
            'income_statement',
            'Resultat net',
            _extract_decimal_values_from_section_row(
                lines,
                section_marker='Evolution du Resultat Net',
                row_label=row_label,
                count=2,
            ),
        ),
    }

    periods: list[FinancialPeriodRecord] = []
    financial_lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=normalized_symbol,
                fiscal_year=fiscal_year,
                source_domain='emitteurs',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=publication_date,
                source_document_url=resolved_report_url,
                source_document_title=resolved_report_title,
                source_document_date=publication_date,
                extraction_method='official_pdf_text_extraction',
                coverage_ratio=0.2,
                quality_flag='reported' if fiscal_year == 2022 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': normalized_symbol,
                    'comparative_value': fiscal_year != 2022,
                    'statement_unit': 'million_xof',
                    'extraction_scope': 'group_press_release',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            financial_lines.append(
                FinancialStatementLineRecord(
                    company_symbol=normalized_symbol,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='emitteurs',
                    source_document_url=resolved_report_url,
                    source_document_title=resolved_report_title,
                    source_document_date=publication_date,
                    quality_flag='reported' if fiscal_year == 2022 else 'reported_comparative',
                )
            )

    return periods, financial_lines, []
