from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class InvestorProfileRecommendation:
    slug: str
    title: str
    reason: str


@dataclass(slots=True)
class InvestorProfileAssessmentResult:
    score: int
    max_score: int
    risk_profile: str
    risk_profile_label: str
    investment_style: str
    investment_style_label: str
    style_hint: str
    recommendations: list[InvestorProfileRecommendation]


RISK_PROFILE_LABELS = {
    "prudent": "Prudent",
    "equilibre": "Equilibre",
    "dynamique": "Dynamique",
}

INVESTMENT_STYLE_LABELS = {
    "revenu_regulier": "Revenu regulier",
    "bonne_affaire": "Bonne affaire",
    "croissance": "Croissance",
    "occasion_tactique": "Occasion tactique",
}

STYLE_HINTS = {
    "revenu_regulier": "Vous regardez d'abord le flux, la regularite et la qualite du dividende.",
    "bonne_affaire": "Vous aimez acheter quand le prix vous semble en dessous de la valeur.",
    "croissance": "Vous cherchez les societes qui gagnent en taille ou en qualite.",
    "occasion_tactique": "Vous savez patienter pour entrer sur une fenetre de prix interessante.",
}

QUESTION_POINTS = {
    "horizon": {
        "moins_2": 1,
        "de_2_a_5": 2,
        "de_5_a_8": 3,
        "plus_8": 4,
    },
    "reaction": {
        "vendre": 1,
        "attendre": 2,
        "renforcer": 3,
        "acheter_plus": 4,
    },
    "objective": {
        "dividendes": 1,
        "equilibre": 2,
        "croissance": 3,
        "opportunites": 4,
    },
    "budget_share": {
        "moins_10": 1,
        "de_10_a_20": 2,
        "de_20_a_35": 3,
        "plus_35": 4,
    },
    "liquidity": {
        "evite": 1,
        "petite_ligne": 2,
        "attends": 3,
        "pas_bloquant": 4,
    },
}

PROFILE_RECOMMENDATIONS = {
    "prudent": [
        InvestorProfileRecommendation(
            slug="fondations-brvm",
            title="Fondations BRVM",
            reason="Posez les bases et les reflexes avant de chercher un titre.",
        ),
        InvestorProfileRecommendation(
            slug="premiers-ordres",
            title="Premiers ordres et portefeuille",
            reason="Apprenez a ouvrir, executer et suivre vos premiers ordres sans improviser.",
        ),
    ],
    "equilibre": [
        InvestorProfileRecommendation(
            slug="lecture-financiere",
            title="Lecture financiere",
            reason="Equilibrez revenus, solidite et perspective de croissance.",
        ),
        InvestorProfileRecommendation(
            slug="these-dinvestissement",
            title="These d'investissement",
            reason="Transformez une idee en dossier clair et defensible.",
        ),
    ],
    "dynamique": [
        InvestorProfileRecommendation(
            slug="valorisation-avancee",
            title="Valorisation avancee",
            reason="Ajustez votre lecture du prix, de la valeur et des ecarts.",
        ),
        InvestorProfileRecommendation(
            slug="pilotage-professionnel",
            title="Pilotage professionnel",
            reason="Gerez l'entree, la taille et la sortie avec methode.",
        ),
    ],
}


def _score_answer(question_key: str, answer: str) -> int:
    try:
        return QUESTION_POINTS[question_key][answer]
    except KeyError as exc:  # pragma: no cover - defensive guard
        raise ValueError(f"unknown assessment answer for {question_key}") from exc


def _profile_from_score(score: int) -> str:
    if score <= 8:
        return "prudent"
    if score <= 14:
        return "equilibre"
    return "dynamique"


def evaluate_investor_profile(answers: dict[str, str]) -> InvestorProfileAssessmentResult:
    score = sum(
        _score_answer(question_key, answers[question_key])
        for question_key in ("horizon", "reaction", "objective", "budget_share", "liquidity")
    )
    risk_profile = _profile_from_score(score)
    investment_style = answers["style"]

    if investment_style not in INVESTMENT_STYLE_LABELS:
        raise ValueError("unknown investment style")

    return InvestorProfileAssessmentResult(
        score=score,
        max_score=20,
        risk_profile=risk_profile,
        risk_profile_label=RISK_PROFILE_LABELS[risk_profile],
        investment_style=investment_style,
        investment_style_label=INVESTMENT_STYLE_LABELS[investment_style],
        style_hint=STYLE_HINTS[investment_style],
        recommendations=list(PROFILE_RECOMMENDATIONS[risk_profile]),
    )
