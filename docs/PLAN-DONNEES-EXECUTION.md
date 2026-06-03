# Plan Donnees et Execution

## 1. Objet

Ce document sert de base d'execution pour la collecte, la normalisation et le chargement des donnees du projet BRVM Insight / Agent IA BRVM.

Il aligne quatre choses :

- les besoins metier reels du produit ;
- les tables deja presentes dans le backend Python ;
- les sources autorisees et leur niveau de fiabilite ;
- l'ordre d'execution bout en bout pour charger la base sans casser la tracabilite.

## 2. Source de verite

Pour l'execution, les references canoniques sont :

- `docs/ARCHITECTURE_BRVM_AGENT.md`
- `docs/BRVM_AGENT_IA_PLAN_COMPLET.md`
- `docs/TODO-02-Data-Collection.md`
- `docs/TODO-03-Analysis-Modules.md`
- `docs/TODO-04-Sentiment-RAG.md`

Le document `docs/Design_docs/01-DOCUMENTATION-COMPLETE.md` reste utile pour la vision produit et l'UX, mais pas comme reference technique de la couche data.

## 3. Etat actuel

- La base est migree jusqu'a `0005_analysis_orchestrator`.
- Les tables metier sont vides ; seule `alembic_version` contient une ligne.
- Le projet dispose deja des tables d'ingestion, d'analyse, de RAG, de sentiment et d'orchestration.
- Le projet dispose aussi de scripts de backfill pour l'univers, les prix et les documents.
- Une partie de la zone brute existe deja sous `storage/raw/`, mais elle n'est pas encore exploitee comme base de verite metier.

## 4. Principes non negociables

1. Toute donnee chargee doit avoir une provenance explicite.
2. Toute source non officielle reste un fallback ou un outil de recoupement.
3. Aucun calcul d'investissement ne doit dependre d'une valeur inventee par l'UI ou le LLM.
4. Tout document source doit etre conserve avant extraction semantique.
5. Toute absence de donnees doit produire un `gap`, pas un silence.
6. Toute valeur financiere extraite doit etre rattachee a un document, une annee, une methode et un niveau de confiance.

## 5. Hierarchie des sources

### Tier 1 - Canoniques

- `brvm.org`
- sites officiels des emetteurs
- `amf-umoa.org`
- `bceao.int`

Usage : univers, documents officiels, publications reglementaires, calendrier, contexte macro, annonces corporate, validation primaire.

### Tier 1 bis - Recoupement fort

- `sikafinance.com`

Usage : historique de prix, recoupement, couverture quand la source officielle est lacunaire.

### Tier 2 - Recoupement secondaire

- `richbourse.com`
- `africabourse.com`

Usage : detection d'ecarts, verification secondaire, jamais comme unique preuve d'une valeur finale.

### Tier 3 - Contexte seulement

- `jeuneafrique.com`
- `apanews.net`

Usage : contexte recent, narratif, sentiment. Jamais pour les fondamentaux comptables.

## 6. Paquets de donnees a collecter

### 6.1 Referentiel societes

But : disposer d'une fiche maitresse par emetteur.

Donnees minimales :

- ticker BRVM
- raison sociale
- aliases et variantes historiques
- ISIN
- secteur
- pays
- statut actif
- date de premiere cotation si disponible
- domaine officiel emetteur
- domaine relations investisseurs

Tables cibles :

- existante : `listed_companies`
- a ajouter : `company_aliases`

Source principale : BRVM, site emetteur.

Controle qualite : unicite ticker, unicite ISIN quand disponible, mapping alias -> ticker unique.

### 6.2 Referentiel marche

But : fiabiliser les periodes de cotation et le contexte de marche.

Donnees minimales :

- calendrier de seance
- jours fermes
- horaires officiels
- indices BRVM
- compartiments ou categories utiles

Tables cibles :

- existante : `market_calendar`
- a ajouter : `market_indices`

Source principale : BRVM, BCEAO si contexte macro associe.

Controle qualite : pas de doublons date, horodatage stable, calendrier complet sur l'horizon d'analyse.

### 6.3 Prix quotidiens 10 ans

But : alimenter la liquidite, le regime technique, les graphiques et une partie de la valorisation.

Donnees minimales :

- date de seance
- open
- high
- low
- close
- volume
- valeur echangee
- source primaire
- source secondaire si recoupement
- flag qualite

Tables cibles :

- existante : `market_prices_daily`
- existantes de support : `ingestion_runs`, `raw_http_payloads`, `ingestion_gaps`

Source principale : BRVM.
Fallback : SikaFinance.
Recoupement : RichBourse, AfricaBourse.

Controle qualite :

- OHLC coherent
- prix strictement positifs
- volume negatif interdit
- dates dans la plage demandee
- trous de seance mesures
- divergences inter-sources journalisees

### 6.4 Dividendes et actions corporate

But : rendre le sous-score dividende reel, et non derive d'heuristiques.

Donnees minimales :

- dividende brut/net par action
- devise
- exercice concerne
- date de detachement
- date de mise en paiement
- split, regroupement, attribution gratuite, augmentation de capital si applicables

Tables cibles :

- a ajouter : `dividends`
- recommande : `corporate_actions`

Sources principales : BRVM, AMF-UMOA, assemblees generales, rapports annuels, communiques emetteurs.

Controle qualite : raccord exact avec l'exercice fiscal, document source obligatoire, detection des changements d'unite.

### 6.5 Etats financiers 10 ans

But : alimenter le moteur analytique deterministe.

Donnees minimales requises par le moteur actuel :

- chiffre d'affaires
- resultat net
- capitaux propres
- dettes financieres
- EBIT / resultat operationnel
- charges d'interets
- flux de tresorerie operationnel
- dividendes verses

Donnees fortement recommandees :

- tresorerie et equivalents
- EBITDA
- capex
- nombre d'actions
- total bilan
- passifs courants et non courants

Tables cibles :

- existante : `financial_statement_lines`
- a ajouter : `financial_periods`

Sources principales : rapports annuels, rapports semestriels, etats financiers officiels, annexes emetteurs, publications AMF-UMOA.

Controle qualite :

- document source obligatoire
- page ou extrait obligatoire
- methode d'extraction tracee
- confidence score trace
- mapping OHADA / SYSCOA centralise
- ecarts majeurs recenses dans `ingestion_gaps`

### 6.6 Documents et preuves

But : assurer l'auditabilite et le RAG cite.

Donnees minimales :

- URL d'origine
- page ou index de decouverte
- checksum fichier
- chemin de stockage
- type MIME
- type de document
- date document
- societe rattachee
- domaine source
- niveau de confiance

Tables cibles :

- existantes : `raw_http_payloads`, `source_documents`, `document_chunks`, `document_embeddings`, `citation_records`, `analysis_citations`

Sources principales : BRVM, emetteurs, AMF-UMOA.

Controle qualite : pas de doublon par checksum, versionnage si un document change, chunking stable et cite.

### 6.7 Actualites et sentiment

But : produire un signal de contexte recent a faible poids.

Donnees minimales :

- URL article
- titre
- corps
- date de publication
- domaine source
- langue
- score de pertinence
- score de sentiment
- lien eventuel avec un ticker

Tables cibles :

- existantes : `news_articles`, `sentiment_snapshots`

Sources principales : communiques officiels, AMF-UMOA, BRVM.
Sources secondaires : presse Tier 3 apres filtrage strict.

Controle qualite : deduplication, exclusion hors sujet, poids de confiance par source, separation stricte entre news et verite comptable.

### 6.8 Macro et regulation

But : contextualiser l'analyse et preparer les alertes/regles prudentes.

Donnees minimales :

- taux BCEAO utiles
- inflation UEMOA
- evenements reglementaires impactant le marche

Tables cibles :

- soit extension de `source_documents` et `document_chunks`
- soit future table dediee si le volume devient important

Source principale : BCEAO, AMF-UMOA.

Controle qualite : date officielle, source officielle, classification explicite.

## 7. Tables existantes a exploiter immediatement

### Ingestion

- `source_registry`
- `ingestion_runs`
- `raw_http_payloads`
- `source_documents`
- `ingestion_gaps`

### Referentiels et marche

- `listed_companies`
- `market_calendar`
- `market_prices_daily`
- `price_intraday`

### Fondamentaux et analyse

- `financial_statement_lines`
- `daily_factors`
- `company_snapshots`
- `risk_flags`
- `valuation_bands`

### Knowledge, citations, sentiment

- `document_chunks`
- `document_embeddings`
- `citation_records`
- `news_articles`
- `sentiment_snapshots`

### Orchestration

- `analysis_runs`
- `analysis_reports`
- `analysis_citations`
- `realtime_events`

## 8. Tables a ajouter avant execution complete

Ces tables sont necessaires pour sortir d'un MVP fragile et eliminer les approximations :

- `company_aliases`
- `market_indices`
- `financial_periods`
- `dividends`
- `corporate_actions` (recommande)

Motif : l'architecture canonique les attend, alors que le schema actuel force sinon des reconstructions partielles ou des trous de couverture.

## 9. Matrice source -> donnee -> table

| Domaine | Source primaire | Source fallback | Tables cibles | Frequence | Validation minimum |
|---|---|---|---|---|---|
| Referentiel societes | BRVM | Emetteurs | `listed_companies`, `company_aliases` | backfill + mensuel | ticker unique, alias resolus |
| Calendrier et marche | BRVM | BCEAO si contexte | `market_calendar`, `market_indices` | annuel + ajustements | pas de dates manquantes critiques |
| Prix quotidiens | BRVM | SikaFinance | `market_prices_daily`, `raw_http_payloads`, `ingestion_runs` | quotidien + backfill 10 ans | OHLCV coherents, trous journalises |
| Dividendes | BRVM, emetteurs, AMF | SikaFinance pour recoupement | `dividends`, `corporate_actions` | annuel / evenementiel | document source obligatoire |
| Etats financiers | Rapports emetteurs | AMF-UMOA, BRVM | `financial_periods`, `financial_statement_lines` | annuel / semestriel | page, methode, confiance |
| Documents | BRVM, emetteurs, AMF | recherche ciblee allowlist | `source_documents`, `raw_http_payloads` | continu | checksum, statut, provenance |
| RAG | Documents officiels | aucun | `document_chunks`, `document_embeddings`, `citation_records` | apres extraction | chunk stable, citation remontable |
| News / sentiment | Communiques officiels | presse Tier 3 | `news_articles`, `sentiment_snapshots` | quotidien | dedup, pertinence, poids source |
| Macro / reglementaire | BCEAO, AMF | aucun | `source_documents`, `document_chunks` | mensuel / evenementiel | source officielle uniquement |

## 10. Ordre d'execution bout en bout

### Phase A - Gouvernance et schema

Sorties :

- figer le schema cible
- ajouter les tables manquantes
- synchroniser le `source_registry`
- figer la liste des tickers MVP et des domaines emetteurs

Gate : plus aucune donnee critique n'a besoin d'etre simulee par l'API.

### Phase B - Referentiel et calendrier

Sorties :

- `listed_companies` alimentee
- alias resolus
- `market_calendar` alimentee
- indices BRVM prets si table ajoutee

Gate : tout ticker charge dans le pipeline peut etre resolu de facon stable.

### Phase C - Prix quotidiens 10 ans

Sorties :

- backfill 10 ans sur l'univers MVP
- recoupement BRVM / SikaFinance
- trous et divergences journalises

Gate : les graphiques, la liquidite et le regime technique peuvent tourner sans fallback factice.

### Phase D - Documents officiels 10 ans

Sorties :

- decouverte par societe et par annee
- telechargement et stockage brut
- `source_documents` et `ingestion_gaps` alimentes

Gate : chaque annee et chaque societe ont une couverture documentaire mesuree.

### Phase E - Extraction financiere et normalisation OHADA / SYSCOA

Sorties :

- dictionnaire de mapping stabilise
- `financial_periods` et `financial_statement_lines` alimentes
- score de confiance par ligne
- revue des cas ambigus

Gate : les inputs minimaux du moteur analytique existent sans invention de valeurs.

### Phase F - Dividendes et corporate actions

Sorties :

- historique dividendes 10 ans
- evenements corporate charges
- raccord exercice / date / ticker fiabilise

Gate : le sous-score dividende devient mesurable reellement.

### Phase G - News, sentiment et RAG

Sorties :

- `document_chunks` et `document_embeddings` indexes
- `news_articles` dedoublonnees
- `sentiment_snapshots` produits

Gate : une question metier peut remonter une citation fiable et un contexte recent faible poids.

### Phase H - Analytics et orchestration

Sorties :

- `daily_factors`
- `company_snapshots`
- `risk_flags`
- `valuation_bands`
- `analysis_runs`, `analysis_reports`, `analysis_citations`

Gate : une analyse complete peut etre produite sans fallback synthetique cote UI.

## 11. Backlog immediat de preparation

### Lot 1 - A faire avant tout backfill massif

- ajouter les migrations pour `company_aliases`, `market_indices`, `financial_periods`, `dividends`
- definir la nomenclature des types de documents
- definir la nomenclature des `line_code` OHADA / SYSCOA
- lister l'univers MVP officiel et les domaines emetteurs

### Lot 2 - A faire juste apres

- lancer `backfill_sync_source_registry.py`
- lancer le backfill univers
- charger le calendrier de marche
- lancer le backfill prix 10 ans

### Lot 3 - Ensuite

- lancer le backfill documents
- produire un rapport de couverture par societe et par annee
- prioriser l'extraction sur les societes a meilleure couverture documentaire

## 12. Definition of Done par famille de donnees

Une famille de donnees est consideree comme prete quand :

- elle a une source principale explicite ;
- elle est stockee en brut avant transformation ;
- elle est chargee dans ses tables cibles ;
- ses trous sont journalises ;
- son niveau de confiance est mesurable ;
- ses tests de coherence passent ;
- elle ne force plus l'API a fabriquer de valeurs de remplacement.

## 13. Risques a surveiller en execution

- BRVM et AMF-UMOA peuvent presenter des fragilites TLS ou HTML.
- Les rapports PDF peuvent etre scannes et mal structurés.
- Les dividendes et actions corporate peuvent etre disperses sur plusieurs documents.
- Les symboles et libelles OHADA peuvent varier dans le temps.
- La tentation de remplir les trous avec des heuristiques UI doit etre refusee.

## 14. Prochaine etape d'execution recommandee

Commencer par le Lot 1. Tant que le schema cible n'est pas complete pour les alias, les dividendes et les periodes financieres, lancer un backfill massif preparera des donnees inexploitables ou partiellement orphelines.
