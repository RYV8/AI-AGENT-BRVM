from __future__ import annotations

from pathlib import Path

from app.academy.seed import ACADEMY_SEED
from app.academy.seed import COURSE_COVER_URLS
from app.academy.seed import build_resource_asset_url


def test_academy_seed_keeps_videos_external_and_maps_internal_supports() -> None:
    debutant = next(track for track in ACADEMY_SEED if track["slug"] == "debutant")
    first_lesson = debutant["courses"][0]["lessons"][0]
    video_resource = next(resource for resource in first_lesson["resources"] if resource["resource_type"] == "video")
    pdf_resource = next(resource for resource in first_lesson["resources"] if resource["resource_type"] == "file")

    assert build_resource_asset_url(video_resource) is None
    assert pdf_resource["url"].startswith("/app/academie/supports/")


def test_academy_seed_includes_practical_supports() -> None:
    track_by_slug = {track["slug"]: track for track in ACADEMY_SEED}

    debutant = track_by_slug["debutant"]
    intermediaire = track_by_slug["intermediaire"]
    expert = track_by_slug["expert"]

    debutant_resources = [
        resource["title"]
        for course in debutant["courses"]
        for lesson in course["lessons"]
        for resource in lesson["resources"]
    ]
    intermediaire_resources = [
        resource["title"]
        for course in intermediaire["courses"]
        for lesson in course["lessons"]
        for resource in lesson["resources"]
    ]
    expert_resources = [
        resource["title"]
        for course in expert["courses"]
        for lesson in course["lessons"]
        for resource in lesson["resources"]
    ]

    assert "Fiches reflexes debutant" in debutant_resources
    assert "Exercices guides debutant" in debutant_resources
    assert "Quiz final debutant" in debutant_resources
    assert "Simulation du premier achat complet" in debutant_resources

    assert "Analyse rapide d'une action" in intermediaire_resources
    assert "Fiche watchlist simple" in intermediaire_resources
    assert "Note d'investissement" in intermediaire_resources
    assert "Cas pratiques intermediaire" in intermediaire_resources
    assert "Modele de these d'investissement" in intermediaire_resources
    assert "Quiz final intermediaire" in intermediaire_resources
    assert "Simulation de these d'investissement" in intermediaire_resources

    assert "Cas avances expert" in expert_resources
    assert "Suivi de portefeuille" in expert_resources
    assert "Modele portefeuille expert" in expert_resources
    assert "Tests de resistance expert" in expert_resources
    assert "Quiz final expert" in expert_resources
    assert "Construction et defense d'un portefeuille" in expert_resources


def test_academy_support_files_exist() -> None:
    base_dir = Path(__file__).resolve().parents[2] / "frontend" / "public" / "academy" / "resources"

    assert (base_dir / "commun" / "glossaire_brvm.md").is_file()
    assert (base_dir / "commun" / "glossaire_ratios_financiers.md").is_file()
    assert (base_dir / "commun" / "profil_investisseur_simple.md").is_file()
    assert (base_dir / "debutant" / "simulation-du-premier-achat-complet.md").is_file()
    assert (base_dir / "intermediaire" / "simulation-de-these-d-investissement.md").is_file()
    assert (base_dir / "expert" / "construction-et-defense-d-un-portefeuille.md").is_file()
    assert (base_dir / "intermediaire" / "analyse_rapide_action.md").is_file()
    assert (base_dir / "intermediaire" / "fiche_watchlist_simple.md").is_file()
    assert (base_dir / "intermediaire" / "note_investissement.md").is_file()
    assert (base_dir / "expert" / "suivi_portefeuille.md").is_file()


def test_academy_course_cover_files_exist() -> None:
    base_dir = Path(__file__).resolve().parents[2] / "frontend" / "public" / "academy" / "covers"

    for url in COURSE_COVER_URLS.values():
        assert (base_dir / Path(url).name).is_file()
