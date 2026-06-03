import "server-only";

import { access, readFile } from "node:fs/promises";
import path from "node:path";

type AcademySupportEntry = {
  title: string;
  description: string;
  filePath: string;
};

export type AcademySupportLevel = "commun" | "debutant" | "intermediaire" | "expert";

export function slugifyAcademySupportTitle(value: string): string {
  return value
    .normalize("NFKD")
    .replace(/[^\x00-\x7F]/g, "")
    .replace(/[^a-zA-Z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .toLowerCase();
}

const ACADEMY_SUPPORT_ENTRIES: AcademySupportEntry[] = [
  {
    title: "Profil investisseur simple",
    description: "Lecture simple des grands profils pour guider le test investisseur.",
    filePath: "academy/resources/commun/profil_investisseur_simple.md",
  },
  {
    title: "Fiche memoire BRVM",
    description: "Rappel du circuit d'un ordre et des acteurs du marche.",
    filePath: "academy/resources/debutant/fiche-memoire-brvm.md",
  },
  {
    title: "Grille objectif et horizon",
    description: "Support pour cadrer l'objectif, l'horizon et le budget.",
    filePath: "academy/resources/debutant/grille-objectif-et-horizon.md",
  },
  {
    title: "Fiche risque et volatilite",
    description: "Repere simple pour distinguer bruit de marche et vrai risque.",
    filePath: "academy/resources/debutant/fiche-risque-et-volatilite.md",
  },
  {
    title: "Check-list ouverture de compte",
    description: "Document a utiliser avant rendez-vous avec un SGI.",
    filePath: "academy/resources/debutant/check-list-ouverture-de-compte.md",
  },
  {
    title: "Simulateur de frais",
    description: "Aide-memoire pour estimer l'impact du cout total.",
    filePath: "academy/resources/debutant/simulateur-de-frais.md",
  },
  {
    title: "Carnet de suivi debutant",
    description: "Petit canevas pour suivre sa premiere ligne BRVM.",
    filePath: "academy/resources/debutant/carnet-de-suivi-debutant.md",
  },
  {
    title: "Fiches reflexes debutant",
    description: "Repères simples a consulter avant d'agir.",
    filePath: "academy/resources/debutant/fiches_reflexes.md",
  },
  {
    title: "Exercices guides debutant",
    description: "Petites pratiques pour s'entrainer pas a pas.",
    filePath: "academy/resources/debutant/exercices_guides.md",
  },
  {
    title: "Quiz final debutant",
    description: "Validation des reflexes de base avant de passer au niveau suivant.",
    filePath: "academy/resources/debutant/quiz_final.md",
  },
  {
    title: "Simulation du premier achat complet",
    description: "Capstone debutant pour preparer un premier ordre du debut a la revue.",
    filePath: "academy/resources/debutant/simulation-du-premier-achat-complet.md",
  },
  {
    title: "Modele de these d'investissement",
    description: "Gabarit pratique pour rediger une these claire.",
    filePath: "academy/resources/intermediaire/modele_these.md",
  },
  {
    title: "Grille de lecture du bilan",
    description: "Support de revision avec les postes a verifier.",
    filePath: "academy/resources/intermediaire/grille-de-lecture-du-bilan.md",
  },
  {
    title: "Analyse rapide d'une action",
    description: "Fiche de lecture rapide pour trier une valeur avant une these complete.",
    filePath: "academy/resources/intermediaire/analyse_rapide_action.md",
  },
  {
    title: "Fiche simple des styles d'investissement",
    description: "Support pour relier objectifs, horizon et facon d'investir.",
    filePath: "academy/resources/intermediaire/fiche-simple-des-styles-d-investissement.md",
  },
  {
    title: "Fiche watchlist simple",
    description: "Liste de suivi pour garder les dossiers en observation.",
    filePath: "academy/resources/intermediaire/fiche_watchlist_simple.md",
  },
  {
    title: "Check-list taille de position",
    description: "Aide-memoire pour cadrer la taille d'une ligne avant l'achat.",
    filePath: "academy/resources/intermediaire/check-list-taille-de-position.md",
  },
  {
    title: "Plan de lecture rapport annuel",
    description: "Guide de lecture rapide pour les rapports annuels BRVM.",
    filePath: "academy/resources/intermediaire/plan-de-lecture-rapport-annuel.md",
  },
  {
    title: "Grille red flags gouvernance",
    description: "Liste de controle pour construire une watchlist prudente.",
    filePath: "academy/resources/intermediaire/grille-red-flags-gouvernance.md",
  },
  {
    title: "Tableau des ratios essentiels",
    description: "Resume des ratios a suivre selon le secteur.",
    filePath: "academy/resources/intermediaire/tableau-des-ratios-essentiels.md",
  },
  {
    title: "Fiche dividende durable",
    description: "Aide-memoire pour evaluer la qualite du dividende.",
    filePath: "academy/resources/intermediaire/fiche-dividende-durable.md",
  },
  {
    title: "Modele de fiche sectorielle",
    description: "Template pour preparer une revue de secteur.",
    filePath: "academy/resources/intermediaire/modele-de-fiche-sectorielle.md",
  },
  {
    title: "Guide de valorisation simple",
    description: "Support pratique pour cadrer une fourchette de prix.",
    filePath: "academy/resources/intermediaire/guide-de-valorisation-simple.md",
  },
  {
    title: "Memo execution liquide",
    description: "Fiche pratique pour eviter de surpayer une ligne peu liquide.",
    filePath: "academy/resources/intermediaire/memo-execution-liquide.md",
  },
  {
    title: "Modele DCF simplifie",
    description: "Support pour construire un encadrement de valeur raisonnable.",
    filePath: "academy/resources/intermediaire/modele-dcf-simplifie.md",
  },
  {
    title: "Checklist moat et management",
    description: "Questions de revue qualitative avant investissement.",
    filePath: "academy/resources/intermediaire/checklist-moat-et-management.md",
  },
  {
    title: "Fiche normalisation comptable",
    description: "Aide-memoire pour retraiter les chiffres avant valorisation.",
    filePath: "academy/resources/intermediaire/fiche-normalisation-comptable.md",
  },
  {
    title: "Tableau de sensibilites DCF",
    description: "Support pour tester les hypotheses de valorisation.",
    filePath: "academy/resources/intermediaire/tableau-de-sensibilites-dcf.md",
  },
  {
    title: "Guide des comparables sectoriels",
    description: "Repere pour selectionner de vrais pairs de comparaison.",
    filePath: "academy/resources/intermediaire/guide-des-comparables-sectoriels.md",
  },
  {
    title: "Checklist capital allocation",
    description: "Questions de lecture pour juger la qualite de l'allocation du capital.",
    filePath: "academy/resources/intermediaire/checklist-capital-allocation.md",
  },
  {
    title: "Grille banques et P/B",
    description: "Support de lecture pour les valeurs financieres cotees.",
    filePath: "academy/resources/intermediaire/grille-banques-et-p-b.md",
  },
  {
    title: "Note d'investissement",
    description: "Format court pour consigner une decision avant achat ou renforcement.",
    filePath: "academy/resources/intermediaire/note_investissement.md",
  },
  {
    title: "Cas pratiques intermediaire",
    description: "Scenarios guides pour appliquer les methodes de lecture.",
    filePath: "academy/resources/intermediaire/cas_pratiques.md",
  },
  {
    title: "Quiz final intermediaire",
    description: "Test de validation du niveau intermediaire.",
    filePath: "academy/resources/intermediaire/quiz_final.md",
  },
  {
    title: "Simulation de these d'investissement",
    description: "Capstone intermediaire pour construire une these complete et exploitable.",
    filePath: "academy/resources/intermediaire/simulation-de-these-d-investissement.md",
  },
  {
    title: "Modele portefeuille expert",
    description: "Cadre de construction et de suivi d'un portefeuille.",
    filePath: "academy/resources/expert/modele_portefeuille.md",
  },
  {
    title: "Tableau de bord macro de suivi",
    description: "Modele simple pour surveiller les facteurs macro utiles.",
    filePath: "academy/resources/expert/tableau-de-bord-macro-de-suivi.md",
  },
  {
    title: "Memo position sizing",
    description: "Fiche pratique pour calibrer une position sur un titre peu liquide.",
    filePath: "academy/resources/expert/memo-position-sizing.md",
  },
  {
    title: "Fiche anti-biais investisseur",
    description: "Aide-memoire pour garder une discipline de decision.",
    filePath: "academy/resources/expert/fiche-anti-biais-investisseur.md",
  },
  {
    title: "Guide corporate actions",
    description: "Repere pour mesurer dilution, relution et impact sur la these.",
    filePath: "academy/resources/expert/guide-corporate-actions.md",
  },
  {
    title: "Fiche d'allocation selon votre style",
    description: "Support pour dimensionner un portefeuille selon votre facon d'investir.",
    filePath: "academy/resources/expert/fiche-d-allocation-selon-votre-style.md",
  },
  {
    title: "Grille d'invalidation de these",
    description: "Support pour documenter les criteres de sortie.",
    filePath: "academy/resources/expert/grille-d-invalidation-de-these.md",
  },
  {
    title: "Tableau de stress test macro",
    description: "Modele pour evaluer l'impact d'un choc sur le portefeuille.",
    filePath: "academy/resources/expert/tableau-de-stress-test-macro.md",
  },
  {
    title: "Tests de resistance expert",
    description: "Scenarios pour mesurer la robustesse d'un portefeuille.",
    filePath: "academy/resources/expert/tests_resistance.md",
  },
  {
    title: "Cas avances expert",
    description: "Cas guides pour travailler les decisions complexes.",
    filePath: "academy/resources/expert/cas_avances.md",
  },
  {
    title: "Suivi de portefeuille",
    description: "Cadre simple pour revoir une ligne et la piloter dans le temps.",
    filePath: "academy/resources/expert/suivi_portefeuille.md",
  },
  {
    title: "Quiz final expert",
    description: "Validation des reflexes de valorisation et de gestion du risque.",
    filePath: "academy/resources/expert/quiz_final.md",
  },
  {
    title: "Construction et defense d'un portefeuille",
    description: "Capstone expert pour construire, suivre et invalider un portefeuille.",
    filePath: "academy/resources/expert/construction-et-defense-d-un-portefeuille.md",
  },
  {
    title: "Glossaire BRVM simple",
    description: "Definitions claires pour les termes de base de l'academie.",
    filePath: "academy/resources/commun/glossaire_brvm.md",
  },
  {
    title: "Glossaire ratios financiers",
    description: "Repères utiles pour lire les chiffres avec méthode.",
    filePath: "academy/resources/commun/glossaire_ratios_financiers.md",
  },
];

const ACADEMY_SUPPORT_BY_SLUG = new Map(
  ACADEMY_SUPPORT_ENTRIES.map((entry) => [slugifyAcademySupportTitle(entry.title), entry] as const),
);

const ACADEMY_SUPPORT_LEVELS = ["commun", "debutant", "intermediaire", "expert"] as const;
const ACADEMY_SUPPORT_ROOT = path.join(process.cwd(), "public", "academy", "resources");

async function pathExists(candidatePath: string): Promise<boolean> {
  try {
    await access(candidatePath);
    return true;
  } catch {
    return false;
  }
}

async function resolveSupportFilePath(slug: string, entry?: AcademySupportEntry): Promise<string | null> {
  if (entry) {
    const absoluteEntryPath = path.join(process.cwd(), "public", entry.filePath);
    if (await pathExists(absoluteEntryPath)) {
      return absoluteEntryPath;
    }
  }

  for (const level of ACADEMY_SUPPORT_LEVELS) {
    const candidatePath = path.join(ACADEMY_SUPPORT_ROOT, level, `${slug}.md`);
    if (await pathExists(candidatePath)) {
      return candidatePath;
    }
  }

  return null;
}

function fallbackTitleFromSlug(slug: string): string {
  return slug
    .split("-")
    .filter(Boolean)
    .map((part) => part[0]?.toUpperCase() + part.slice(1))
    .join(" ")
    .trim();
}

export function getAcademySupportLevelFromFilePath(filePath: string | null): AcademySupportLevel | null {
  if (!filePath) {
    return null;
  }

  const normalized = filePath.split(path.sep).join("/");
  const match = normalized.match(/academy\/resources\/(commun|debutant|intermediaire|expert)\//);
  return (match?.[1] as AcademySupportLevel | undefined) ?? null;
}

export function getAcademySupportPdfUrlByFilePath(filePath: string | null): string | null {
  if (!filePath) {
    return null;
  }

  const level = getAcademySupportLevelFromFilePath(filePath);
  if (!level) {
    return null;
  }

  const fileName = path.basename(filePath, path.extname(filePath));
  return `/academy/support-pdfs/${level}/${fileName}.pdf`;
}

export function getAcademySupportPdfUrlByTitle(title: string): string | null {
  const entry = ACADEMY_SUPPORT_BY_SLUG.get(slugifyAcademySupportTitle(title));
  return getAcademySupportPdfUrlByFilePath(entry?.filePath ?? null);
}

function stripLeadingHeading(content: string): string {
  return content.replace(/^#\s+.*(?:\r?\n)+/, "").trim();
}

function buildFallbackContent(title: string, description: string): string {
  return [
    `## ${title}`,
    "",
    description,
    "",
    "## Comment l'utiliser",
    "- Reprenez le cours associe.",
    "- Relisez les exemples BRVM.",
    "- Verifiez que le support colle a votre profil et a votre horizon.",
    "",
    "## Message central",
    "Ce support complete la lecon et sert de repere pratique pendant la revision.",
  ].join("\n");
}

export type AcademySupportDocument = {
  slug: string;
  title: string;
  description: string;
  content: string;
  source_label: string;
  file_path: string | null;
  pdf_url: string | null;
  is_fallback: boolean;
};

export async function loadAcademySupportDocument(
  slug: string,
  title?: string | null,
  description?: string | null,
): Promise<AcademySupportDocument> {
  const entry = ACADEMY_SUPPORT_BY_SLUG.get(slug);
  const resolvedTitle = (title?.trim() || entry?.title || fallbackTitleFromSlug(slug) || "Support academie").trim();
  const resolvedDescription = (description?.trim() || entry?.description || "Support complementaire de l'academie.").trim();
  const resolvedFilePath = await resolveSupportFilePath(slug, entry);

  if (resolvedFilePath) {
    const content = stripLeadingHeading(await readFile(resolvedFilePath, "utf8"));
    const publicRoot = path.join(process.cwd(), "public");
    const relativeFilePath = path.relative(publicRoot, resolvedFilePath).split(path.sep).join("/");

    return {
      slug,
      title: resolvedTitle,
      description: resolvedDescription,
      content,
      source_label: "Support interne",
      file_path: relativeFilePath,
      pdf_url: getAcademySupportPdfUrlByFilePath(relativeFilePath),
      is_fallback: false,
    };
  }

  return {
    slug,
    title: resolvedTitle,
    description: resolvedDescription,
    content: buildFallbackContent(resolvedTitle, resolvedDescription),
    source_label: "Support genere",
    file_path: entry?.filePath ?? null,
    pdf_url: getAcademySupportPdfUrlByFilePath(entry?.filePath ?? null),
    is_fallback: true,
  };
}
