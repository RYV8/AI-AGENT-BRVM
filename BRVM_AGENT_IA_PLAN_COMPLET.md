# Plan de Realisation Complet
## Agent IA d'Analyse BRVM

## 1. Finalite

Construire un agent IA capable d'analyser une societe cotee a la BRVM sur 10 ans, de produire un rapport argumente et cite, puis d'aider un decideur a choisir entre :

- `ACHETER`
- `ACHAT_PRUDENT`
- `ATTENDRE`
- `NE_PAS_ACHETER`
- `DONNEES_INSUFFISANTES`

## 2. Decisions figees apres audit

1. Le coeur du produit est deterministe : ingestion, normalisation, facteurs, score et garde-fous sont implementes en Python.
2. Le LLM sert a la synthese, a l'extraction faible confiance, au Q&A et aux explications d'alertes.
3. Le projet doit etre multi-fournisseurs par architecture, mais executable des aujourd'hui avec le fournisseur de `Configuration.txt`.
4. Les embeddings du RAG restent locaux au MVP.
5. Les anciens TODOs en minuscules sont archives.
6. Les horaires de marche sont externalises en configuration et calendrier.

## 3. Stack cible

### 3.1 IA et ML

- `gpt-5.3-codex` pour le developpement
- `gpt-5.4-mini` pour extraction et operations frequentes
- `gpt-5.4` pour analyse standard, synthese et Q&A expert
- `gpt-5.4-pro` pour cas premium ou contestes
- `gpt-5.4-nano` pour classification courte et alertes
- `kimi-k2.5` pour les longs contextes documentaires
- `claude-sonnet-4-6` et `claude-opus-4-7` a ajouter comme second fournisseur d'analyse texte
- `gemini-2.5-pro`, `gemini-2.5-flash` et `gemini-2.5-flash-live` a ajouter selon besoins recherche / temps reel / voice
- `BAAI/bge-m3` en local pour embeddings et RAG

### 3.2 Produit et data

- `FastAPI`
- `PostgreSQL 15 + TimescaleDB + pgvector`
- `Redis`
- `Next.js`
- `pandas`, `numpy`, `pymupdf`, `camelot`, OCR local

## 4. Feuille de route par phases

### Phase 0. Fondations et interfaces IA

Objectif : disposer d'un depot executable, d'une configuration stable et d'une couche de routage LLM propre.

Sorties :

- structure backend / frontend
- configuration centralisee
- compose local
- migrations initiales
- client OpenAI-compatible pour le fournisseur actuel
- registre de modeles et profils de routage

Gate de sortie : un service FastAPI minimal demarre, la base fonctionne, le client LLM actuel est teste, le routeur est pret pour accueillir Anthropic et Google plus tard.

### Phase 1. Collecte brute des donnees

Objectif : collecter sans perdre la provenance.

Sorties :

- registre des sources par tier
- collecte officielle BRVM
- historique de marche depuis SikaFinance
- telechargement des rapports et publications
- logs d'ingestion et stockage brut

Gate de sortie : le projet sait telecharger et historiser ses sources, avec checksums, erreurs et metadonnees.

### Phase 2. Normalisation et qualite

Objectif : transformer la donnee brute en tables propres et auditables.

Sorties :

- mapping OHADA / SYSCOA
- tables normalisees de prix, dividendes et line items
- score de confiance par valeur
- file de revue manuelle pour cas incertains

Gate de sortie : les fondamentaux et prix prioritaires sont exploitables sans bricolage manuel dans la logique de score.

### Phase 3. Moteur analytique deterministe

Objectif : produire des facteurs et une recommendation explicable sans LLM.

Sorties :

- qualite financiere
- valorisation
- dividende
- liquidite
- regime technique simple
- sentiment agrege faible poids
- recommendation finale avec caps metier

Gate de sortie : a donnees identiques, le score est reproductible et testable.

### Phase 4. Base de connaissance et sentiment

Objectif : rendre les documents et actualites interrogeables avec citations.

Sorties :

- chunking documentaire
- embeddings locaux
- recherche hybride
- pipeline de sentiment sur actualites BRVM
- snapshots de contexte et preuves citees

Gate de sortie : l'orchestrateur peut retrouver des extraits fiables et les citer.

### Phase 5. Orchestrateur IA

Objectif : convertir les snapshots analytiques en rapports, Q&A et explications courtes.

Sorties :

- evidence pack structure
- schemas de sortie JSON et Markdown
- profils de routage standard / premium / recherche / court
- validations de citations
- fallback multi-modeles

Gate de sortie : un rapport complet est genere de bout en bout avec citations et sans calcul laisse au LLM.

### Phase 6. API et interface

Objectif : exposer l'analyse a un utilisateur final.

Sorties :

- endpoints FastAPI
- SSE et WebSocket
- dashboard Next.js
- pages ticker, comparaison et Q&A
- visualisation claire du score, des risques et des preuves

Gate de sortie : un utilisateur peut consulter, lancer et comprendre une analyse sans lire la base.

### Phase 7. Surveillance de seance

Objectif : completer l'analyse de fond par une veille de marche a faible frequence.

Sorties :

- polling de seance
- moteur d'anomalies
- explications courtes
- flux temps reel cote frontend

Gate de sortie : les evenements intraday sont visibles sans perturber le moteur fondamental.

### Phase 8. Operations, evaluation et deploiement

Objectif : rendre le systeme pilotable, observable et deployable.

Sorties :

- CI/CD
- observabilite applicative et LLM
- jeux de tests d'extraction et de factualite
- tableaux de bord cout / latence / qualite
- sauvegardes et playbooks

Gate de sortie : le systeme peut etre deploye et surveille proprement.

## 5. Strategie multi-fournisseurs detaillee

Principe : on ne multiplie pas les modeles pour le plaisir. On les selectionne parce qu'ils sont meilleurs sur une tache precise.

- Standard productif : `gpt-5.4`
- Volume et extraction : `gpt-5.4-mini`
- Triage tres court : `gpt-5.4-nano`
- Premium / arbitrage : `gpt-5.4-pro` et plus tard `claude-opus-4-7`
- Grand contexte : `kimi-k2.5`
- Deuxieme fournisseur texte a ajouter : `claude-sonnet-4-6`
- Deuxieme fournisseur rapide a ajouter : `gemini-2.5-flash`
- Recherche web profonde reservee aux analystes : `gpt-5.4` avec recherche ou `gemini deep research`

Regle produit : tant qu'un nouveau fournisseur n'est pas integre, teste et pilote en cout, il ne devient pas une dependance dure du chemin critique.

## 6. Mesures de succes

### Data

- backfill reussi sur l'univers MVP
- taux d'echec d'ingestion mesure et journalise
- couverture de donnees connue par societe

### Analyse

- score reproductible
- caps metier bien appliques
- `DONNEES_INSUFFISANTES` correctement declenche

### LLM

- rapport sans allegation non sourcee
- citations valides
- fallback controle si schema non respecte

### Produit

- latence acceptable sur analyse standard
- visualisation immediate du score, de la conviction et des risques
- comprehension claire de la limitation de liquidite

## 7. Risques majeurs et reponses

- Donnees financieres incompletes : gerer des scores de couverture et une sortie `DONNEES_INSUFFISANTES`.
- Scraping fragile : prevoir source registry, retries, monitoring et tiers de sources.
- Illusion de liquidite : separer liquidite du score et plafonner la recommandation.
- Sur-usage du LLM : interdire les calculs au modele et valider les sorties.
- Cout non pilote : tracer tokens, latence et taux de fallback par profil.
- Prompt injection via documents ou web : isoler le contenu externe comme evidence, jamais comme instruction.

## 8. Ordre de livraison officiel

L'ordre canonique reste :

1. `TODO-01-Infrastructure.md`
2. `TODO-02-Data-Collection.md`
3. `TODO-03-Analysis-Modules.md`
4. `TODO-04-Sentiment-RAG.md`
5. `TODO-06-Agent-Orchestrator.md`
6. `TODO-07-API-Backend.md`
7. `TODO-08-Frontend-Dashboard.md`
8. `TODO-05-Realtime-Engine.md`
9. `TODO-09-Operations-Deployment.md`

Le temps reel reste volontairement apres le coeur data / score pour ne pas construire une couche de bruit avant d'avoir un moteur fiable.
