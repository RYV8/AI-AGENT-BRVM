const TRACK_COVER_URLS = {
  debutant: "/academy/covers/niveau-debutant.png",
  intermediaire: "/academy/covers/niveau-intermediaire.png",
  expert: "/academy/covers/niveau-expert.png",
} as const;

const COURSE_COVER_URLS = {
  "fondations-brvm": "/academy/covers/lecon-01-ecosysteme-brvm.png",
  "premiers-ordres": "/academy/covers/lecon-09-passer-son-premier-ordre.png",
  "lecture-financiere": "/academy/covers/lecon-15-lire-rapport-annuel.png",
  "these-dinvestissement": "/academy/covers/lecon-20-rediger-une-these.png",
  "valorisation-avancee": "/academy/covers/lecon-23-dcf-pragmatique.png",
  "pilotage-professionnel": "/academy/covers/lecon-37-stress-tests-macro-uemoa.png",
} as const;

const LESSON_COVER_URLS = {
  "ecosysteme-brvm": "/academy/covers/lecon-01-ecosysteme-brvm.png",
  "lire-une-cotation": "/academy/covers/lecon-02-lire-une-cotation.png",
  "objectif-horizon-budget": "/academy/covers/lecon-03-objectif-horizon-budget.png",
  "risque-et-volatilite": "/academy/covers/lecon-04-risque-et-volatilite.png",
  "liquidite-et-volume": "/academy/covers/lecon-05-liquidite-et-volume.png",
  "ouvrir-un-compte-sgi": "/academy/covers/lecon-06-ouvrir-un-compte-sgi.png",
  "diversification-et-ordres": "/academy/covers/lecon-07-diversification-et-ordres.png",
  "frais-et-cout-total": "/academy/covers/lecon-08-frais-et-cout-total.png",
  "passer-son-premier-ordre": "/academy/covers/lecon-09-passer-son-premier-ordre.png",
  "suivi-premier-portefeuille": "/academy/covers/lecon-10-suivi-premier-portefeuille.png",
  "lire-un-bilan": "/academy/covers/lecon-11-lire-un-bilan.png",
  "compte-resultat-cashflow": "/academy/covers/lecon-12-compte-resultat-cashflow.png",
  "profil-investisseur-brvm": "/academy/covers/lecon-13-profil-investisseur-brvm.png",
  "horizon-taille-position": "/academy/covers/lecon-14-horizon-taille-position.png",
  "lire-rapport-annuel": "/academy/covers/lecon-15-lire-rapport-annuel.png",
  "gouvernance-red-flags": "/academy/covers/lecon-16-gouvernance-red-flags.png",
  "ratios-essentiels-brvm": "/academy/covers/lecon-17-ratios-essentiels-brvm.png",
  "dividende-brvm": "/academy/covers/lecon-18-dividende-brvm.png",
  "analyse-sectorielle-brvm": "/academy/covers/lecon-19-analyse-sectorielle-brvm.png",
  "rediger-une-these": "/academy/covers/lecon-20-rediger-une-these.png",
  "valorisation-simple": "/academy/covers/lecon-21-valorisation-simple.png",
  "liquidite-et-execution": "/academy/covers/lecon-22-liquidite-et-execution.png",
  "dcf-pragmatique": "/academy/covers/lecon-23-dcf-pragmatique.png",
  "comparables-et-moat": "/academy/covers/lecon-24-comparables-et-moat.png",
  "normalisation-comptable": "/academy/covers/lecon-25-normalisation-comptable.png",
  "sensibilites-dcf": "/academy/covers/lecon-26-sensibilites-dcf.png",
  "comparables-sectoriels": "/academy/covers/lecon-27-comparables-sectoriels.png",
  "capital-allocation-moat": "/academy/covers/lecon-28-capital-allocation-moat.png",
  "banques-et-valeur-comptable": "/academy/covers/lecon-29-banques-et-valeur-comptable.png",
  "macro-uemoa-et-risque": "/academy/covers/lecon-30-macro-uemoa-et-risque.png",
  "discipline-de-suivi": "/academy/covers/lecon-31-discipline-de-suivi.png",
  "position-sizing-et-liquidite": "/academy/covers/lecon-32-position-sizing-et-liquidite.png",
  "suivi-et-invalidation": "/academy/covers/lecon-33-suivi-et-invalidation.png",
  "gestion-des-biais": "/academy/covers/lecon-34-gestion-des-biais.png",
  "corporate-actions-et-dilution": "/academy/covers/lecon-35-corporate-actions-et-dilution.png",
  "portefeuille-par-profil": "/academy/covers/lecon-36-portefeuille-par-profil.png",
  "stress-tests-macro-uemoa": "/academy/covers/lecon-37-stress-tests-macro-uemoa.png",
} as const;

export function getAcademyTrackCoverUrl(trackSlug: string): string | null {
  return TRACK_COVER_URLS[trackSlug as keyof typeof TRACK_COVER_URLS] ?? null;
}

export function getAcademyCourseCoverUrl(courseSlug: string): string | null {
  return COURSE_COVER_URLS[courseSlug as keyof typeof COURSE_COVER_URLS] ?? null;
}

export function getAcademyLessonCoverUrl(lessonSlug: string): string | null {
  return LESSON_COVER_URLS[lessonSlug as keyof typeof LESSON_COVER_URLS] ?? null;
}

