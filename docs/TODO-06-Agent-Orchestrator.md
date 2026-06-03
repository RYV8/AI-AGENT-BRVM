# TODO-06 - Orchestrateur IA et generation de rapports

## Mission

Convertir un snapshot analytique et un paquet de preuves en rapport exploitable, Q&A cite et explications courtes, avec un routage multi-fournisseurs propre et des garde-fous stricts.

## Ownership

Ce lot possede :

- `backend/app/orchestrator/*`
- `analysis_runs`, `analysis_reports`, `analysis_citations`
- prompts applicatifs, schemas de sortie, validations

## Philosophie de conception

Le chemin critique n'utilise pas de ReAct libre. Le pipeline est deterministe :

1. charger le snapshot analytique
2. verifier la completude et les blocages
3. recuperer les preuves RAG
4. construire un `evidence_pack`
5. router vers le profil LLM adapte
6. valider JSON, citations et recommandations
7. persister le resultat final

## Modes obligatoires

- `analysis_standard`
- `analysis_premium`
- `qa_grounded`
- `research_web`
- `realtime_explain`

## Travaux a realiser

1. Definir le schema canonique de l'evidence pack : metriques, sous-scores, flags, niveau de couverture, extraits documentaires cites.
2. Definir le schema de sortie du rapport JSON : recommendation, confiance, facteurs, risques, limitations, citations, metadata modele.
3. Generer une version Markdown propre a partir du JSON valide.
4. Connecter l'orchestrateur au `LLMRouter` et aux profils `report_standard`, `report_premium`, `route_short`, `research_web`.
5. Mettre en place une chaine de fallback :
   - echec schema
   - citations absentes
   - latence ou indisponibilite fournisseur
6. Ajouter un mode de seconde opinion optionnelle pour cas premium ou faible confiance : `gpt-5.4-pro` puis plus tard `claude-opus-4-7`.
7. Isoler completement le mode `research_web` pour qu'il n'ecrive jamais directement dans le score d'investissement automatique.
8. Mettre en place des validations contre les prompts injections en traitant les documents externes comme donnees, jamais comme instructions.

## Contrat de sortie minimal

Toute analyse standard doit contenir :

- une recommendation
- un score global
- une confiance
- jusqu'a trois facteurs positifs
- jusqu'a trois risques
- une section `limitations`
- des citations ou references d'extraits
- le modele et le profil utilises

## Strategie modele par mode

- `analysis_standard` : `gpt-5.4` puis `claude-sonnet-4-6`
- `analysis_premium` : `gpt-5.4-pro` puis `claude-opus-4-7`
- `qa_grounded` : `gpt-5.4` ou `gpt-5.4-mini` selon longueur
- `research_web` : `gpt-5.4` avec recherche, ou plus tard `gemini deep research`
- `realtime_explain` : `gpt-5.4-nano` ou `gpt-5.4-mini`

## Regles obligatoires

- Le LLM ne calcule pas les ratios ni le score final brut.
- Le LLM ne peut pas lever seul un cap metier (`DONNEES_INSUFFISANTES`, liquidite critique, red flag majeur).
- Les preuves externes recherche web ne peuvent etre utilisees que si elles sont clairement identifiees comme telles.
- Toute sortie non conforme au schema est rejetee ou retry via fallback.

## Livrables minimaux

- service orchestrateur
- schemas JSON et validateurs
- prompts applicatifs versionnes
- persistance des rapports et citations
- chaine de fallback par profil
- tests d'injection et de non-regression

## Criteres d'acceptation

- Une analyse complete peut etre produite a partir d'un ticker MVP et de ses preuves citees.
- Les cas de donnees insuffisantes sortent proprement sans hallucination.
- Les citations du rapport renvoient a des sources existantes dans la base.
- Le mode `research_web` reste separe du scoring automatique.

## Hors perimetre

- execution d'agents libres sur internet
- autonomie complete sans garde-fous
- portefeuille ou ordres

## Rapport de fin attendu

Fournir :

- le schema du rapport JSON
- les profils LLM relies a chaque mode
- les validations implementees
- les tests realises sur sorties conformes et non conformes
