from __future__ import annotations

import re
import unicodedata
import uuid

ACADEMY_NAMESPACE = uuid.UUID("4d2fe8c2-6b0b-4a9e-a3a5-84e5c8b73965")


def seed_id(*parts: str) -> str:
    key = ":".join(parts)
    return str(uuid.uuid5(ACADEMY_NAMESPACE, key))


ACADEMY_SEED = [
    {
        "slug": "debutant",
        "title": "Parcours Debutant",
        "description": "Construire des bases solides avant le premier investissement sur la BRVM.",
        "level": "Debutant",
        "callout": "Comprendre le marche, ouvrir son compte et executer ses premiers ordres avec methode.",
        "order_index": 1,
        "courses": [
            {
                "slug": "fondations-brvm",
                "title": "Fondations BRVM",
                "description": "Le vocabulaire, les acteurs du marche, le risque et les reflexes de base.",
                "overview": "Ce cours pose les bases de l'investissement BRVM: ecosysteme, acteurs, cotation, risque, liquidite et lecture simple d'une action.",
                "estimated_duration_minutes": 170,
                "order_index": 1,
                "lessons": [
                    {
                        "slug": "ecosysteme-brvm",
                        "title": "L'ecosysteme BRVM",
                        "summary": "Comprendre le role de la BRVM, du DC/BR et des SGI.",
                        "estimated_duration_minutes": 25,
                        "order_index": 1,
                        "content_markdown": """## Objectif
Identifier les acteurs qui rendent possible un investissement a la BRVM.

## Points cles
- La BRVM organise la cotation et la transparence du marche.
- Le DC/BR assure la conservation et le reglement-livraison.
- Les SGI sont l'entree obligatoire pour passer un ordre.

## Bon reflexe investisseur
Avant d'acheter une action, verifiez toujours quelle SGI vous accompagne, quels sont ses frais et quel support elle offre pour le suivi du portefeuille.
""",
                        "resources": [
                            {
                                "resource_type": "video",
                                "title": "Video d'introduction a la BRVM",
                                "description": "Presentation rapide des acteurs du marche.",
                                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                                "mime_type": "video/mp4",
                                "duration_seconds": 420,
                                "order_index": 1,
                                "is_downloadable": False,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Fiche memoire BRVM",
                                "description": "Resume imprimable des acteurs et du circuit d'un ordre.",
                                "url": "https://example.com/academy/brvm-fiche-memoire.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                        ],
                    },
                    {
                        "slug": "lire-une-cotation",
                        "title": "Lire une cotation",
                        "summary": "Decoder cours, variation, volume et rendement.",
                        "estimated_duration_minutes": 30,
                        "order_index": 2,
                        "content_markdown": """## Objectif
Savoir lire une ligne de cotation sans confusion.

## A retenir
- Le dernier cours ne suffit pas: regardez aussi le volume et la regularite des echanges.
- Une forte hausse avec peu de volume peut etre trompeuse.
- Le rendement du dividende doit etre compare a la qualite de l'entreprise.

## Exercice
Choisissez une valeur BRVM et relevez son cours, sa variation, son volume et son rendement de dividende sur la derniere seance disponible.
""",
                        "resources": [
                            {
                                "resource_type": "link",
                                "title": "Page de cotation BRVM",
                                "description": "Source externe pour observer une cotation en direct ou differee.",
                                "url": "https://www.brvm.org/",
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "objectif-horizon-budget",
                        "title": "Objectif, horizon et budget",
                        "summary": "Definir pourquoi on investit et combien on peut immobiliser.",
                        "estimated_duration_minutes": 25,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Clarifier le but avant de chercher la bonne action.

## A cadrer
- Pourquoi vous investissez.
- Sur combien de temps vous pouvez rester investi.
- Combien vous acceptez de bloquer au depart.
- Quelle part de votre patrimoine vous exposez.

## Bon reflexe
N'utilisez pas l'argent dont vous pourriez avoir besoin a court terme.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Grille objectif et horizon",
                                "description": "Support pour cadrer son projet avant le premier achat.",
                                "url": "https://example.com/academy/grille-objectif-horizon.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "risque-et-volatilite",
                        "title": "Risque et volatilite",
                        "summary": "Distinguer mouvement de prix et vrai risque d'entreprise.",
                        "estimated_duration_minutes": 25,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Ne pas confondre un titre qui bouge avec un titre qui est mauvais.

## A retenir
- La volatilite n'est pas toujours le risque principal.
- Le risque reel vient aussi du bilan, de la dette et de la qualite du modele.
- La faible liquidite peut amplifier les mouvements de prix.

## Bon reflexe
Cherchez la cause d'une baisse avant de paniquer ou de renforcer.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche risque et volatilite",
                                "description": "Repere simple pour distinguer bruit de marche et vrai risque.",
                                "url": "https://example.com/academy/fiche-risque-volatilite.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "liquidite-et-volume",
                        "title": "Liquidite et volume",
                        "summary": "Lire la facilite d'achat et de vente d'un titre.",
                        "estimated_duration_minutes": 25,
                        "order_index": 5,
                        "content_markdown": """## Objectif
Eviter d'entrer sur un titre qu'on ne pourra pas sortir proprement.

## Signaux a observer
- Volume moyen.
- Ecart acheteur/vendeur.
- Regulierte des echanges.
- Taille de votre ordre face au carnet.

## Bon reflexe
Sur la BRVM, un bon titre peut rester difficile a executer si la liquidite est trop faible.
""",
                        "resources": [
                            {
                                "resource_type": "link",
                                "title": "Observer le volume BRVM",
                                "description": "Point d'entree pour suivre la liquidite d'une valeur.",
                                "url": "https://www.brvm.org/",
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                ],
            },
            {
                "slug": "premiers-ordres",
                "title": "Premiers ordres et portefeuille",
                "description": "Passer a l'action avec une methode simple et lisible.",
                "overview": "Ce cours couvre l'ouverture du compte, les frais, les types d'ordres, le premier passage d'ordre et le suivi d'un portefeuille prudent.",
                "estimated_duration_minutes": 180,
                "order_index": 2,
                "lessons": [
                    {
                        "slug": "ouvrir-un-compte-sgi",
                        "title": "Ouvrir un compte chez un SGI",
                        "summary": "Les documents, frais et questions a poser avant de signer.",
                        "estimated_duration_minutes": 35,
                        "order_index": 1,
                        "content_markdown": """## Check-list d'ouverture
- Piece d'identite valide.
- Justificatif de domicile si demande.
- RIB ou moyen de versement.

## Questions a poser
- Quels sont les frais de garde et de courtage ?
- Quelle est la qualite du reporting ?
- Comment suivre mes ordres et dividendes ?

## Conseil pratique
Ne choisissez pas une SGI uniquement sur le niveau de frais. La qualite du suivi compte autant que le prix.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Check-list ouverture de compte",
                                "description": "Document a utiliser avant rendez-vous avec un SGI.",
                                "url": "https://example.com/academy/checklist-sgi.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "diversification-et-ordres",
                        "title": "Diversification et types d'ordres",
                        "summary": "Eviter les erreurs classiques lors des premiers achats.",
                        "estimated_duration_minutes": 30,
                        "order_index": 2,
                        "content_markdown": """## Objectif
Apprendre a repartir son risque et a choisir un type d'ordre adapte.

## Les bases
- Ne concentrez pas tout le capital sur une seule valeur.
- Utilisez un ordre limite pour garder la maitrise du prix.
- Fixez a l'avance la taille maximale de chaque ligne.

## Regle simple
Un debutant peut commencer avec trois a cinq lignes de qualite, plutot qu'un portefeuille trop disperse et mal suivi.
""",
                        "resources": [
                            {
                                "resource_type": "video",
                                "title": "Passer son premier ordre limite",
                                "description": "Demonstration pas a pas avec un exemple simple.",
                                "url": "https://www.youtube.com/watch?v=oHg5SJYRHA0",
                                "mime_type": "video/mp4",
                                "duration_seconds": 510,
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "frais-et-cout-total",
                        "title": "Frais et cout total",
                        "summary": "Comprendre le poids des frais avant le premier achat.",
                        "estimated_duration_minutes": 25,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Evaluer le cout reel d'un aller-retour en bourse.

## A regarder
- Courtage.
- Frais de garde.
- Frais annexes eventuels.
- Impact des petits ordres sur le rendement final.

## Bon reflexe
Un petit portefeuille est plus sensible aux frais qu'un gros portefeuille.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Simulateur de frais",
                                "description": "Aide-memoire pour estimer l'impact du cout total.",
                                "url": "https://example.com/academy/simulateur-frais.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "passer-son-premier-ordre",
                        "title": "Passer son premier ordre",
                        "summary": "Aller de l'intention a l'achat sans improviser.",
                        "estimated_duration_minutes": 25,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Savoir preparer une premiere operation de bout en bout.

## Etapes
- Verifier le titre.
- Definir le prix maximum accepte.
- Choisir un ordre limite.
- Verifier le montant total avant validation.

## Bon reflexe
Ne validez jamais un ordre sans connaitre votre prix plafond.
""",
                        "resources": [
                            {
                                "resource_type": "video",
                                "title": "Premier ordre BRVM",
                                "description": "Demonstration simple de la preparation d'un premier achat.",
                                "url": "https://www.youtube.com/watch?v=oHg5SJYRHA0",
                                "mime_type": "video/mp4",
                                "duration_seconds": 420,
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "suivi-premier-portefeuille",
                        "title": "Suivi du premier portefeuille",
                        "summary": "Mettre en place une routine simple de suivi.",
                        "estimated_duration_minutes": 25,
                        "order_index": 5,
                        "content_markdown": """## Objectif
Ne pas abandonner le suivi apres l'achat.

## Routine minimale
- Noter la raison de l'achat.
- Revoir les resultats publies.
- Suivre la ligne et son poids dans le portefeuille.
- Verifier si la these tient toujours.

## Erreur a eviter
Regarder le prix tous les jours sans aucun cadre de decision.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Carnet de suivi debutant",
                                "description": "Petit canevas pour suivre sa premiere ligne BRVM.",
                                "url": "https://example.com/academy/carnet-suivi-debutant.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Fiches reflexes debutant",
                                "description": "Repères simples a consulter avant d'agir.",
                                "url": "https://example.com/academy/fiches-reflexes-debutant.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Exercices guides debutant",
                                "description": "Petites pratiques pour s'entrainer pas a pas.",
                                "url": "https://example.com/academy/exercices-guides-debutant.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 3,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Quiz final debutant",
                                "description": "Validation des reflexes de base avant de passer au niveau suivant.",
                                "url": "https://example.com/academy/quiz-final-debutant.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 4,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Simulation du premier achat complet",
                                "description": "Capstone de fin de niveau pour preparer un premier ordre de bout en bout.",
                                "url": "https://example.com/academy/simulation-du-premier-achat-complet.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 5,
                                "is_downloadable": True,
                            }
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "intermediaire",
        "title": "Parcours Intermediaire",
        "description": "Lire les chiffres, comparer les entreprises et construire une these claire.",
        "level": "Intermediaire",
        "callout": "Passer d'un investisseur curieux a un investisseur structure.",
        "order_index": 2,
        "courses": [
            {
                "slug": "lecture-financiere",
                "title": "Lecture financiere BRVM",
                "description": "Lire bilan, resultat, dividende et gouvernance sans noyer l'essentiel.",
                "overview": "Ce cours se concentre sur la lecture operationnelle d'un rapport annuel BRVM, des ratios de base, de la gouvernance et des signaux de qualite.",
                "estimated_duration_minutes": 270,
                "order_index": 1,
                "lessons": [
                    {
                        "slug": "lire-un-bilan",
                        "title": "Lire un bilan",
                        "summary": "Identifier actifs, dette, liquidite et structure financiere.",
                        "estimated_duration_minutes": 35,
                        "order_index": 1,
                        "content_markdown": """## Ce qu'il faut chercher
- La qualite des actifs.
- Le poids de la dette.
- La tresorerie disponible.

## Reflexe BRVM
Sur les valeurs peu liquides, un bilan fragile peut amplifier fortement le risque de baisse durable.

## Question guide
L'entreprise peut-elle absorber un choc sans se refinancer dans de mauvaises conditions ?
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Grille de lecture du bilan",
                                "description": "Support de revision avec les postes a verifier.",
                                "url": "https://example.com/academy/grille-bilan.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "compte-resultat-cashflow",
                        "title": "Compte de resultat et cash-flow",
                        "summary": "Relier croissance, marge et generation de cash.",
                        "estimated_duration_minutes": 40,
                        "order_index": 2,
                        "content_markdown": """## Objectif
Ne pas confondre resultat comptable et veritable creation de cash.

## Points cles
- Le chiffre d'affaires doit se traduire en marge durable.
- Le cash-flow d'exploitation confirme ou infirme la qualite du resultat.
- Une croissance financee uniquement par l'endettement doit etre examinee de pres.

## Application
Comparez une banque et une teleco: les moteurs de cash ne sont pas les memes, donc les signaux utiles non plus.
""",
                        "resources": [
                            {
                                "resource_type": "link",
                                "title": "Glossaire ratios financiers",
                                "description": "Raccourci de revision des definitions utiles.",
                                "url": "https://example.com/academy/glossaire-ratios",
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "profil-investisseur-brvm",
                        "title": "Quel type d'investisseur suis-je ?",
                        "summary": "Identifier le style qui vous ressemble avant le premier achat.",
                        "estimated_duration_minutes": 30,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Savoir si votre reflexe naturel est de chercher du revenu, une bonne affaire, de la croissance, de la prudence ou une occasion tactique.

## Styles utiles
- Revenu regulier (dividende): cherche un cash visible et lisible.
- Bonne affaire (value): achete avec decote et marge de securite.
- Entreprise qui grandit (croissance): accepte un prix plus eleve si l'execution suit.
- Prudence (defensif): priorite a la protection du capital.
- Occasion tactique (opportuniste): joue les ecarts, mais avec une regle stricte.

## Bon reflexe
La bonne action pour quelqu'un d'autre n'est pas forcement la bonne action pour vous.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Profil investisseur simple",
                                "description": "Lecture simple des grands profils pour guider le test investisseur.",
                                "url": "https://example.com/academy/profil-investisseur-simple.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Fiche simple des styles d'investissement",
                                "description": "Support pour relier objectifs, horizon et facon d'investir.",
                                "url": "https://example.com/academy/grille-profils-investisseur.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "link",
                                "title": "Glossaire BRVM simple",
                                "description": "Definitions claires pour les termes de base de l'academie.",
                                "url": "https://example.com/academy/glossaire-brvm-simple",
                                "order_index": 3,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "horizon-taille-position",
                        "title": "Horizon, objectif et taille de ligne",
                        "summary": "Aligner capital, risque et allocation avant d'entrer.",
                        "estimated_duration_minutes": 30,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Transformer un plan vague en regles simples de portefeuille.

## A cadrer
- Votre horizon reel.
- Votre besoin de revenu ou de croissance.
- Le poids maximum d'une ligne.
- La frequence de suivi acceptable.

## Regle pratique
Sur la BRVM, la taille d'une ligne doit tenir compte de votre conviction, mais aussi de la liquidite disponible.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Check-list taille de position",
                                "description": "Aide-memoire pour cadrer la taille d'une ligne avant l'achat.",
                                "url": "https://example.com/academy/checklist-taille-position.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "lire-rapport-annuel",
                        "title": "Lire un rapport annuel sans se perdre",
                        "summary": "Aller a l'essentiel dans un document dense.",
                        "estimated_duration_minutes": 35,
                        "order_index": 5,
                        "content_markdown": """## Objectif
Lire un rapport annuel dans le bon ordre pour gagner du temps.

## Ordre utile
- Message de la direction.
- Activite et principaux risques.
- Etats financiers.
- Notes et annexes.
- Politique de dividende.

## Reflexe BRVM
Ne lisez pas seulement les chiffres. Cherchez le contexte, les ruptures et ce qui change d'une annee a l'autre.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Plan de lecture rapport annuel",
                                "description": "Guide de lecture rapide pour les rapports annuels BRVM.",
                                "url": "https://example.com/academy/plan-lecture-rapport-annuel.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "gouvernance-red-flags",
                        "title": "Gouvernance, red flags et watchlist",
                        "summary": "Repérer les alertes avant de construire une these.",
                        "estimated_duration_minutes": 30,
                        "order_index": 6,
                        "content_markdown": """## Objectif
Savoir quand un dossier demande plus de prudence que de conviction.

## Signaux a surveiller
- Changement d'auditeur ou retard repetitif.
- Transactions avec parties liees mal expliquees.
- Communication evasive ou incoherente.
- Dividende absent sans explication claire.
- Augmentations de capital a repetition sans creation de valeur visible.

## Bon reflexe
Une belle presentation ne remplace jamais une gouvernance lisible.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche watchlist simple",
                                "description": "Liste de suivi pour garder les dossiers en observation.",
                                "url": "https://example.com/academy/fiche-watchlist-simple.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Grille red flags gouvernance",
                                "description": "Liste de controle pour construire une watchlist prudente.",
                                "url": "https://example.com/academy/grille-red-flags-gouvernance.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "ratios-essentiels-brvm",
                        "title": "Ratios essentiels de l'investisseur BRVM",
                        "summary": "ROE, marge, dette, payout et cash conversion.",
                        "estimated_duration_minutes": 35,
                        "order_index": 7,
                        "content_markdown": """## Objectif
Lire les chiffres qui aident vraiment a decide.

## Ratios utiles
- ROE pour la rentabilite des capitaux.
- Marge operationnelle pour la qualite du modele.
- Dette sur fonds propres pour la solidite.
- Cash conversion pour la qualite du resultat.
- Payout pour la politique de distribution.

## Application
Le bon ratio depend du secteur. Une banque, une teleco et une agro n'ont pas les memes signaux prioritaires.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Tableau des ratios essentiels",
                                "description": "Resume des ratios a suivre selon le secteur.",
                                "url": "https://example.com/academy/tableau-ratios-essentiels.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "dividende-brvm",
                        "title": "Dividende BRVM",
                        "summary": "Rendement, regularite et soutenabilite.",
                        "estimated_duration_minutes": 35,
                        "order_index": 8,
                        "content_markdown": """## Objectif
Comprendre quand un dividende est un vrai signal de qualite.

## A verifier
- Historique de distribution.
- Couverture par le cash.
- Regularite sur plusieurs annees.
- Capacite de maintenir le paiement en periode plus dure.

## Regle simple
Un rendement eleve sans base operationnelle saine est souvent un signal fragile.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche dividende durable",
                                "description": "Aide-memoire pour evaluer la qualite du dividende.",
                                "url": "https://example.com/academy/fiche-dividende-durable.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                ],
            },
            {
                "slug": "these-dinvestissement",
                "title": "Construire une these d'investissement",
                "description": "Passer des donnees a une these claire, puis cadrer le prix et l'execution.",
                "overview": "Ce cours apprend a relier fondamentaux, profil investisseur, valorisation simple et liquidite pour prendre position avec discipline.",
                "estimated_duration_minutes": 140,
                "order_index": 2,
                "lessons": [
                    {
                        "slug": "analyse-sectorielle-brvm",
                        "title": "Analyse sectorielle BRVM",
                        "summary": "Comparer une entreprise a ses vrais pairs dans la sous-region.",
                        "estimated_duration_minutes": 40,
                        "order_index": 1,
                        "content_markdown": """## Pourquoi le secteur compte
Une bonne entreprise dans un secteur deteriore peut produire un mauvais investissement pendant longtemps.

## A regarder
- Dynamique de la demande.
- Pouvoir de prix.
- Reglementation.
- Niveau de concurrence.

## Cas pratique
Comparez les contraintes d'une banque UEMOA et d'une teleco regionale: leurs risques dominants ne sont pas identiques.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Analyse rapide d'une action",
                                "description": "Fiche de lecture rapide pour trier une valeur avant une these complete.",
                                "url": "https://example.com/academy/analyse-rapide-action.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Modele de fiche sectorielle",
                                "description": "Template pour preparer une revue de secteur.",
                                "url": "https://example.com/academy/fiche-sectorielle.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "rediger-une-these",
                        "title": "Rediger une these d'investissement",
                        "summary": "Formuler le pourquoi, le prix et les conditions d'invalidation.",
                        "estimated_duration_minutes": 35,
                        "order_index": 2,
                        "content_markdown": """## Une these complete contient
- Le moteur principal de creation de valeur.
- Les risques clefs.
- Le niveau de prix acceptable.
- Les evenements qui invalident la position.

## Discipline
Une these doit pouvoir etre relue plusieurs mois plus tard. Si elle est vague, elle n'aide pas a tenir la position ou a la couper.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Note d'investissement",
                                "description": "Format court pour consigner une decision avant achat ou renforcement.",
                                "url": "https://example.com/academy/note-investissement.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "video",
                                "title": "Exemple de these sur une valeur BRVM",
                                "description": "Construction d'une these simple et exploitable.",
                                "url": "https://www.youtube.com/watch?v=EE-xtCF3T94",
                                "mime_type": "video/mp4",
                                "duration_seconds": 660,
                                "order_index": 1,
                                "is_downloadable": False,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Modele de these d'investissement",
                                "description": "Gabarit pratique pour rediger une these claire.",
                                "url": "https://example.com/academy/modele-these-investissement.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 3,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Cas pratiques intermediaire",
                                "description": "Scenarios guides pour appliquer les methodes de lecture.",
                                "url": "https://example.com/academy/cas-pratiques-intermediaire.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 4,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Quiz final intermediaire",
                                "description": "Test de validation du niveau intermediaire.",
                                "url": "https://example.com/academy/quiz-final-intermediaire.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 5,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Simulation de these d'investissement",
                                "description": "Capstone de fin de niveau pour rediger une these complete et exploitable.",
                                "url": "https://example.com/academy/simulation-de-these-d-investissement.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 6,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "valorisation-simple",
                        "title": "Valorisation simple",
                        "summary": "Utiliser PER, P/B et marge de securite sans surinterpreter.",
                        "estimated_duration_minutes": 35,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Passer d'un prix observe a une fourchette de valeur lisible.

## Outils utiles
- PER pour les societes plus faciles a lire.
- P/B pour certaines valeurs financieres.
- Fourchette historique pour replacer le prix dans son contexte.

## Bon reflexe
Un multiple seul ne suffit jamais. Il faut le relier a la qualite du business et a la solidite du bilan.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Guide de valorisation simple",
                                "description": "Support pratique pour cadrer une fourchette de prix.",
                                "url": "https://example.com/academy/guide-valorisation-simple.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "liquidite-et-execution",
                        "title": "Liquidite et execution",
                        "summary": "Lire le volume et proteger le prix d'entree.",
                        "estimated_duration_minutes": 30,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Acheter et vendre sans subir la taille du marche.

## A observer
- Volume moyen.
- Ecart entre acheteur et vendeur.
- Taille de votre ordre par rapport au carnet.
- Moment d'entree et de sortie.

## Regle pratique
Sur un marche peu liquide, l'ordre limite et le fractionnement de l'execution comptent souvent plus que l'impatience.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Memo execution liquide",
                                "description": "Fiche pratique pour eviter de surpayer une ligne peu liquide.",
                                "url": "https://example.com/academy/memo-execution-liquide.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "expert",
        "title": "Parcours Expert",
        "description": "Affiner la valorisation, la gestion du risque et la discipline d'un portefeuille exigeant.",
        "level": "Expert",
        "callout": "Transformer une bonne analyse en process d'investissement durable.",
        "order_index": 3,
        "courses": [
            {
                "slug": "valorisation-avancee",
                "title": "Valorisation avancee",
                "description": "DCF, comparables et analyse qualitative avances pour les dossiers BRVM.",
                "overview": "Ce cours relie les techniques de valorisation aux limites pratiques du marche regional et a la qualite des donnees disponibles.",
                "estimated_duration_minutes": 245,
                "order_index": 1,
                "lessons": [
                    {
                        "slug": "dcf-pragmatique",
                        "title": "DCF pragmatique",
                        "summary": "Utiliser le DCF comme cadre de reflexion, pas comme machine a precision trompeuse.",
                        "estimated_duration_minutes": 45,
                        "order_index": 1,
                        "content_markdown": """## Point de vigilance
Un DCF ne compense pas des hypotheses faibles. Plus l'horizon est lointain, plus l'erreur potentielle grandit.

## Ce qui compte vraiment
- Les drivers de cash.
- Le cout du capital coherent.
- Le scenario central et les bornes basses/hautes.

## Usage recommandee
Le DCF sert a encadrer une valeur raisonnable, pas a justifier n'importe quel prix souhaite a l'avance.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Modele DCF simplifie",
                                "description": "Support pour construire un encadrement de valeur raisonnable.",
                                "url": "https://example.com/academy/modele-dcf.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "comparables-et-moat",
                        "title": "Comparables et moat",
                        "summary": "Combiner multiples boursiers et qualite du business model.",
                        "estimated_duration_minutes": 35,
                        "order_index": 2,
                        "content_markdown": """## Comparables utiles
Un multiple n'a de sens que compare a des entreprises proches en qualite, croissance et risque.

## Moat
Cherchez les preuves d'un avantage defendable: marque, cout, reseau, distribution, reglementation ou execution superieure.

## Synthese
Un multiple eleve peut etre acceptable si le moat est durable et visible. L'inverse est egalement vrai.
""",
                        "resources": [
                            {
                                "resource_type": "link",
                                "title": "Checklist moat et management",
                                "description": "Questions de revue qualitative avant investissement.",
                                "url": "https://example.com/academy/checklist-moat-management",
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "normalisation-comptable",
                        "title": "Normalisation comptable",
                        "summary": "Nettoyer les chiffres avant comparaison.",
                        "estimated_duration_minutes": 35,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Comparer des entreprises sur une base propre.

## A corriger
- Elements non recurrents.
- Produits ou charges exceptionnels.
- Effets de perimetre.
- Chiffres retraites sans tracabilite.

## Bon reflexe
Une croissance visible n'a de valeur que si la base de calcul reste comparable d'une annee a l'autre.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche normalisation comptable",
                                "description": "Aide-memoire pour retraiter les chiffres avant valorisation.",
                                "url": "https://example.com/academy/fiche-normalisation-comptable.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "sensibilites-dcf",
                        "title": "Sensibilites et scenarios DCF",
                        "summary": "Tester la valeur selon plusieurs hypotheses.",
                        "estimated_duration_minutes": 35,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Voir si la valeur tient quand les hypotheses bougent.

## Jeux de scenarios
- Central: cas le plus plausible.
- Haussier: execution au-dessus des attentes.
- Baissier: ralentissement, marge sous pression, cout du capital plus eleve.

## Point cle
Si la valeur s'effondre au moindre changement d'hypothese, la these est fragile.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Tableau de sensibilites DCF",
                                "description": "Support pour tester les hypotheses de valorisation.",
                                "url": "https://example.com/academy/tableau-sensibilites-dcf.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "comparables-sectoriels",
                        "title": "Comparables sectoriels",
                        "summary": "Comparer avec les bons pairs et la bonne bande de multiples.",
                        "estimated_duration_minutes": 30,
                        "order_index": 5,
                        "content_markdown": """## Objectif
Eviter les faux comparables.

## A comparer
- Modele economique.
- Marge.
- Croissance.
- Intensite capitalistique.
- Risque pays et gouvernance.

## Regle pratique
Une teleco, une banque et un industriel ne se lisent pas avec le meme multiple de la meme facon.
""",
                        "resources": [
                            {
                                "resource_type": "link",
                                "title": "Guide des comparables sectoriels",
                                "description": "Repere pour selectionner de vrais pairs de comparaison.",
                                "url": "https://example.com/academy/guide-comparables-sectoriels",
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "capital-allocation-moat",
                        "title": "Capital allocation et moat",
                        "summary": "Relier reinvestissement, dividende et avantage durable.",
                        "estimated_duration_minutes": 35,
                        "order_index": 6,
                        "content_markdown": """## Objectif
Comprendre ce que la direction fait du cash cree.

## Questions a poser
- L'entreprise reinvestit-elle avec rendement ?
- La dette finance-t-elle une croissance utile ?
- Le dividende est-il prioritaire ou opportuniste ?
- Le moat est-il visible dans le temps ?

## Conclusion
Une bonne allocation du capital renforce la valeur; une mauvaise la dilue.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Checklist capital allocation",
                                "description": "Questions de lecture pour juger la qualite de l'allocation du capital.",
                                "url": "https://example.com/academy/checklist-capital-allocation.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "banques-et-valeur-comptable",
                        "title": "Banques et valeur comptable",
                        "summary": "Lire les financieres avec ROE, P/B et cout du risque.",
                        "estimated_duration_minutes": 30,
                        "order_index": 7,
                        "content_markdown": """## Objectif
Savoir evaluer une banque sans l'appliquer a un industriel.

## Points utiles
- ROE et rentabilite des fonds propres.
- P/B et rapport au capital.
- Cout du risque et qualite du portefeuille de credit.
- Solidite du bilan.

## Reflexe BRVM
Sur les financieres, la valeur comptable et la qualite du bilan pesent davantage que sur d'autres secteurs.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Grille banques et P/B",
                                "description": "Support de lecture pour les valeurs financieres cotees.",
                                "url": "https://example.com/academy/grille-banques-pb.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                ],
            },
            {
                "slug": "pilotage-professionnel",
                "title": "Pilotage professionnel du portefeuille",
                "description": "Suivi de positions, liquidite, scenario macro et discipline d'execution.",
                "overview": "Ce cours met l'accent sur la gestion active d'un portefeuille BRVM avec un cadre de risque explicite.",
                "estimated_duration_minutes": 265,
                "order_index": 2,
                "lessons": [
                    {
                        "slug": "macro-uemoa-et-risque",
                        "title": "Macro UEMOA et risque portefeuille",
                        "summary": "Relier les taux, la liquidite et le cycle economique aux positions.",
                        "estimated_duration_minutes": 35,
                        "order_index": 1,
                        "content_markdown": """## Variables a suivre
- Taux et cout du financement.
- Inflation et pouvoir d'achat.
- Pression reglementaire par secteur.

## Effet portefeuille
Le risque macro ne touche pas toutes les lignes de la meme facon. Votre allocation doit en tenir compte.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Tableau de bord macro de suivi",
                                "description": "Modele simple pour surveiller les facteurs macro utiles.",
                                "url": "https://example.com/academy/tableau-bord-macro.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "discipline-de-suivi",
                        "title": "Discipline de suivi et reallocation",
                        "summary": "Savoir conserver, renforcer ou alleger avec une logique explicite.",
                        "estimated_duration_minutes": 35,
                        "order_index": 2,
                        "content_markdown": """## Cadre de suivi
- Mise a jour des theses.
- Revue des resultats publies.
- Controle du poids des positions.

## Regle professionnelle
Une bonne idee mal dimensionnee peut abimer un portefeuille autant qu'une mauvaise these. Le suivi du poids des lignes est donc non negociable.
""",
                        "resources": [
                            {
                                "resource_type": "video",
                                "title": "Routine mensuelle de suivi portefeuille",
                                "description": "Exemple de revue periodique disciplinee.",
                                "url": "https://www.youtube.com/watch?v=ub82Xb1C8os",
                                "mime_type": "video/mp4",
                                "duration_seconds": 780,
                                "order_index": 1,
                                "is_downloadable": False,
                            }
                        ],
                    },
                    {
                        "slug": "position-sizing-et-liquidite",
                        "title": "Position sizing et liquidite",
                        "summary": "Adapter la taille de ligne au marche reel.",
                        "estimated_duration_minutes": 35,
                        "order_index": 3,
                        "content_markdown": """## Objectif
Dimensionner une ligne avant d'executer l'ordre.

## A regarder
- Volume moyen.
- Spread acheteur/vendeur.
- Taille de l'ordre par rapport au carnet.
- Conviction relative sur le dossier.

## Regle pratique
Sur la BRVM, la taille d'une position se decide avec la liquidite, pas avec l'impatience.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Memo position sizing",
                                "description": "Fiche pratique pour calibrer une position sur un titre peu liquide.",
                                "url": "https://example.com/academy/memo-position-sizing.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Tests de resistance expert",
                                "description": "Scenarios pour mesurer la robustesse d'un portefeuille.",
                                "url": "https://example.com/academy/tests-resistance-expert.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Cas avances expert",
                                "description": "Cas guides pour travailler les decisions complexes.",
                                "url": "https://example.com/academy/cas-avances-expert.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 3,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "suivi-et-invalidation",
                        "title": "Suivi et invalidation de these",
                        "summary": "Savoir quand conserver, alleger ou sortir.",
                        "estimated_duration_minutes": 30,
                        "order_index": 4,
                        "content_markdown": """## Objectif
Garder une these vivante au lieu de la subir.

## Signaux d'invalidation
- Resultats qui cassent le cas d'investissement.
- Gouvernance qui se degrade.
- Dette qui devient excessive.
- Liquidite qui ne permet plus une sortie propre.
- Prix qui ne laisse plus de marge de securite.

## Regle professionnelle
Une these se suit jusqu'au bout; si elle ne tient plus, on l'ajuste ou on la coupe.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Suivi de portefeuille",
                                "description": "Cadre simple pour revoir une ligne et la piloter dans le temps.",
                                "url": "https://example.com/academy/suivi-portefeuille.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Grille d'invalidation de these",
                                "description": "Support pour documenter les criteres de sortie.",
                                "url": "https://example.com/academy/grille-invalidation-these.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 2,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Modele portefeuille expert",
                                "description": "Cadre de construction et de suivi d'un portefeuille.",
                                "url": "https://example.com/academy/modele-portefeuille-expert.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 3,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Quiz final expert",
                                "description": "Validation des reflexes de valorisation et de gestion du risque.",
                                "url": "https://example.com/academy/quiz-final-expert.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 4,
                                "is_downloadable": True,
                            },
                            {
                                "resource_type": "pdf",
                                "title": "Construction et defense d'un portefeuille",
                                "description": "Capstone de fin de niveau pour construire et defendre un portefeuille BRVM.",
                                "url": "https://example.com/academy/construction-et-defense-d-un-portefeuille.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 5,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "gestion-des-biais",
                        "title": "Gestion des biais cognitifs",
                        "summary": "Repérer les erreurs de jugement les plus couteuses.",
                        "estimated_duration_minutes": 30,
                        "order_index": 5,
                        "content_markdown": """## Objectif
Eviter de confondre conviction et biais.

## Biais frequents
- Ancrage sur un ancien prix.
- Recence apres une hausse ou une baisse rapide.
- Surconfiance apres une bonne operation.
- FOMO quand le marche s'emballe.
- Confirmation selective des donnees.

## Bon reflexe
Si le dossier vous pousse a ignorer les faits, il faut ralentir, pas forcer.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche anti-biais investisseur",
                                "description": "Aide-memoire pour garder une discipline de decision.",
                                "url": "https://example.com/academy/fiche-anti-biais-investisseur.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "corporate-actions-et-dilution",
                        "title": "Corporate actions et dilution",
                        "summary": "Lire les augmentations de capital et leurs effets par action.",
                        "estimated_duration_minutes": 35,
                        "order_index": 6,
                        "content_markdown": """## Objectif
Comprendre ce qui change pour l'actionnaire quand l'entreprise agit sur son capital.

## Cas a suivre
- Augmentation de capital.
- Split ou regroupement.
- Fusion ou absorption.
- Offre publique ou retrait de cote.

## Regle pratique
Une operation de capital ne vaut rien sans lecture de son effet par action.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Guide corporate actions",
                                "description": "Repere pour mesurer dilution, relution et impact sur la these.",
                                "url": "https://example.com/academy/guide-corporate-actions.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "portefeuille-par-profil",
                        "title": "Portefeuille selon votre style d'investissement",
                        "summary": "Construire une allocation qui colle a votre facon d'investir.",
                        "estimated_duration_minutes": 35,
                        "order_index": 7,
                        "content_markdown": """## Objectif
Transformer votre style de depart en portefeuille coherent.

## Exemples
- Revenu regulier (dividende): base defensive et flux.
- Bonne affaire (value): decote et marge de securite.
- Entreprise qui grandit (croissance): qualite de croissance et execution.
- Prudence (defensif): preservation du capital.

## Bon reflexe
Le portefeuille final doit ressembler a votre objectif, pas a un ensemble d'achats isoles.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Fiche d'allocation selon votre style",
                                "description": "Support pour dimensionner un portefeuille selon votre facon d'investir.",
                                "url": "https://example.com/academy/grille-allocation-profil.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                    {
                        "slug": "stress-tests-macro-uemoa",
                        "title": "Stress tests macro UEMOA",
                        "summary": "Tester le portefeuille contre les chocs macro et sectoriels.",
                        "estimated_duration_minutes": 30,
                        "order_index": 8,
                        "content_markdown": """## Objectif
Voir ce que le portefeuille devient si le contexte se degrade.

## Chocs a simuler
- Inflation plus forte.
- Taux de financement plus eleves.
- Pression reglementaire accrue.
- Ralentissement sectoriel.
- Baisse de liquidite sur le marche.

## Regle pratique
Un portefeuille robuste doit survivre a un scenario moins confortable que le scenario central.
""",
                        "resources": [
                            {
                                "resource_type": "pdf",
                                "title": "Tableau de stress test macro",
                                "description": "Modele pour evaluer l'impact d'un choc sur le portefeuille.",
                                "url": "https://example.com/academy/tableau-stress-test-macro.pdf",
                                "mime_type": "application/pdf",
                                "order_index": 1,
                                "is_downloadable": True,
                            }
                        ],
                    },
                ],
            },
        ],
    },
]

COURSE_COVER_URLS = {
    "fondations-brvm": "/academy/covers/lecon-01-ecosysteme-brvm.png",
    "premiers-ordres": "/academy/covers/lecon-09-passer-son-premier-ordre.png",
    "lecture-financiere": "/academy/covers/lecon-15-lire-rapport-annuel.png",
    "these-dinvestissement": "/academy/covers/lecon-20-rediger-une-these.png",
    "valorisation-avancee": "/academy/covers/lecon-23-dcf-pragmatique.png",
    "pilotage-professionnel": "/academy/covers/lecon-37-stress-tests-macro-uemoa.png",
}


def resource_asset_slug(title: str) -> str:
    normalized = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return normalized or str(uuid.uuid4())


def build_resource_asset_url(resource: dict[str, object]) -> str | None:
    url = str(resource.get("url") or "")
    if "example.com/academy/" not in url:
        return None
    title = str(resource.get("title") or "ressource")
    return f"/app/academie/supports/{resource_asset_slug(title)}"


for track in ACADEMY_SEED:
    for course in track.get("courses", []):
        course["cover_image_url"] = COURSE_COVER_URLS.get(course["slug"])
        for lesson in course.get("lessons", []):
            for resource in lesson.get("resources", []):
                asset_url = build_resource_asset_url(resource)
                if asset_url:
                    resource["url"] = asset_url
                    resource["resource_type"] = "file"
                    resource["mime_type"] = "text/html"
                    resource["is_downloadable"] = False
