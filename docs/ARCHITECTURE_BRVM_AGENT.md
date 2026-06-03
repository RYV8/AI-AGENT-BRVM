# Agent IA d'Analyse Boursiere BRVM
## Architecture canonique

## 1. Mission

Construire un systeme capable d'analyser une entreprise cotee a la BRVM sur les 10 dernieres annees, d'expliquer la qualite de l'entreprise, sa valorisation, sa liquidite reelle et ses risques, puis de produire une recommendation prudente et justifiee.

La contrainte centrale du projet est simple : sur la BRVM, la donnee est heterogene, la liquidite est souvent faible et les documents financiers ne sont pas toujours propres. L'architecture doit donc privilegier la tracabilite et la robustesse avant l'effet de demonstration.

## 2. Corrections d'audit appliquees

L'audit des documents d'origine a montre plusieurs problemes :

- une confusion entre les modeles reellement disponibles et les modeles imagines dans les anciens prompts ;
- deux familles de TODOs contradictoires ;
- des horaires de seance BRVM figes differemment selon les fichiers ;
- des liens obsoletes ou non verifies ;
- une tendance a deleguer trop de logique de calcul au LLM.

Cette version corrige ces ecarts et pose une source de verite unique.

## 3. Ressource IA confirmee et capacites externes selectionnees

### 3.1 Fournisseur immediatement disponible

Ressource validee par `Configuration.txt` et appels reussis :

- base URL : `https://build.lewisnote.com/v1`
- route confirmee : `POST /v1/chat/completions`
- options observees : `reasoning_effort`, `stream`, `web_search`
- note d'integration : imposer au moins `16` tokens de sortie sur `chat/completions`

Modeles visibles aujourd'hui :

- `gpt-5.4`
- `gpt-5.4-pro`
- `gpt-5.4-mini`
- `gpt-5.4-nano`
- `gpt-5.3-codex`
- `kimi-k2.5`
- `glm-5.1`

### 3.2 Modeles externes retenus apres recherche web officielle

Les documentations officielles consultees montrent les points suivants :

- OpenAI : `gpt-5.4` est le modele par defaut pour le general-purpose et la plupart des taches de code, avec 1M de contexte et de bonnes capacites agentiques ; `gpt-5.4-pro` sert aux cas plus difficiles ; `gpt-5.4-mini` et `gpt-5.4-nano` couvrent le volume et la latence.
- Anthropic : `claude-opus-4-7` est le plus capable ; `claude-sonnet-4-6` offre un bon equilibre vitesse / intelligence avec 1M de contexte ; `claude-haiku-4-5` vise la vitesse.
- Kimi : `kimi-k2.5` est multimodal, long contexte, oriente agent / code / documents ; les variantes `kimi-k2-thinking` renforcent le raisonnement profond sur 256k de contexte.
- Google : `gemini-2.5-pro` est cible sur les taches complexes ; `gemini-2.5-flash` sur le prix-performance a faible latence ; `gemini-2.5-flash-live` sur les agents conversationnels temps reel.

Conclusion d'architecture : le projet doit etre concu autour d'un routeur multi-fournisseurs par capacite, pas autour d'un nom de modele grave en dur dans les modules metier.

## 4. Principes directeurs

1. Le score d'investissement appartient au code Python, pas au LLM.
2. Toute donnee doit etre rattachee a une source, un timestamp d'ingestion et un niveau de confiance.
3. Les documents bruts sont conserves avant transformation.
4. Si la couverture de donnees est insuffisante, le systeme doit retourner `DONNEES_INSUFFISANTES`.
5. Le chemin de scoring automatique ne depend jamais de `web_search`.
6. Le produit doit fonctionner avec un fournisseur principal et au moins un fallback.
7. Le temps reel ne doit pas contaminer le moteur fondamental.

## 5. Vue d'ensemble

```text
                         +----------------------+
                         |  Dashboard Next.js   |
                         +----------+-----------+
                                    |
                          REST / SSE / WebSocket
                                    |
                         +----------v-----------+
                         |     API FastAPI      |
                         +----------+-----------+
                                    |
              +---------------------+---------------------+
              |                                           |
    +---------v---------+                       +---------v---------+
    | Orchestrateur IA  |                       | Realtime Engine   |
    | rapports et Q&A   |                       | veille de seance  |
    +---------+---------+                       +---------+---------+
              |                                           |
    +---------+----------------------------+              |
    |                                      |              |
+---v----------------+           +---------v---------+    |
| Feature Engine     |           | Knowledge Engine  |    |
| score Python       |           | RAG + citations   |    |
+---+----------------+           +---------+---------+    |
    |                                      |              |
    +------------------+-------------------+--------------+
                       |
             +---------v--------------------------------+
             | PostgreSQL + TimescaleDB + pgvector      |
             +---------+--------------------------------+
                       |
             +---------v--------------------------------+
             | Zone brute: HTML, PDF, RSS, macro, logs  |
             +------------------------------------------+
```

## 6. Couche de routage IA

### 6.1 Objet

Introduire un `LLMRouter` unique, pilote par profils de taches, capable de router une requete vers plusieurs fournisseurs selon :

- capacites requises : JSON, vision, web search, long contexte, audio, tool use ;
- contraintes produit : cout, latence, fallback ;
- mode d'analyse : standard, premium, recherche, court.

### 6.2 Capacites a modeliser dans le registre

Chaque modele doit etre decrit par des metadonnees techniques :

- `provider`
- `model_name`
- `supports_json_schema`
- `supports_vision`
- `supports_web_search`
- `supports_audio_live`
- `context_class`
- `latency_tier`
- `cost_tier`
- `default_reasoning_effort`
- `availability_state`

### 6.3 Profils de routage canoniques

| Profil | Primaire | Fallback | Usage |
| --- | --- | --- | --- |
| `coding_default` | `gpt-5.3-codex` | `gpt-5.4` | Generation et maintenance du code |
| `report_standard` | `gpt-5.4` | `claude-sonnet-4-6` | Rapport principal avec citations |
| `report_premium` | `gpt-5.4-pro` | `claude-opus-4-7` | Cas complexes, faible confiance, audit contradictoire |
| `extract_fast` | `gpt-5.4-mini` | `gemini-2.5-flash` | Extraction structuree, lots, classification |
| `route_short` | `gpt-5.4-nano` | `claude-haiku-4-5` | Routage, alertes courtes, triage |
| `long_context` | `kimi-k2.5` | `gpt-5.4` | Packs documentaires volumineux |
| `research_web` | `gpt-5.4` + `web_search` | `gemini deep research` | Recherche analyste hors score |
| `vision_rescue` | `gpt-5.4` | `kimi-k2.5` | OCR de secours et interpretation d'images |

Decision pragmatique : le MVP doit etre exploitable uniquement avec le fournisseur actuel, mais les interfaces doivent deja permettre l'ajout propre d'Anthropic et Google sans refonte metier.

## 7. Sources de donnees et fiabilite

### 7.1 Tier 1, a considerer comme canonique

- `brvm.org` : source officielle pour cours, indices, publications et bulletins ;
- rapports annuels / semestriels et communiques des emetteurs ;
- `amf-umoa.org` ;
- `bceao.int` ;
- `sikafinance.com` pour l'historique et les recoupements utiles.

Note technique importante : l'audit a montre des particularites TLS sur `brvm.org` et `amf-umoa.org` dans l'environnement courant. Le client de collecte doit supporter une configuration SSL par source, strictement encadree et journalisee.

### 7.2 Tier 2, utiles mais non structurants

- `richbourse.com`
- `africabourse.com`
- le package R `BRVM`, dont le repo existe et expose notamment `BRVM_get`, `BRVM_tickers`, `BRVM_company_info` et `BRVM_rank`

### 7.3 Tier 3, presse et signaux opportunistes

- `jeuneafrique.com/feed/`
- `apanews.net/feed/`
- flux et communiques regionaux dont la stabilite doit etre revalidee regulierement

Sources a sortir des dependances dures :

- `abidjan.net/rss/economie.xml` n'a pas ete valide comme flux exploitable ;
- `agenceecofin.com/rss/actualites` est challenge / fragile.

## 8. Stockage et schema logique

Base principale :

- `PostgreSQL 15`
- `TimescaleDB` pour les series temporelles
- `pgvector` pour la recherche vectorielle
- `Redis` pour cache, verrous et diffusion legere

Tables ou entites minimales :

- `companies`
- `company_aliases`
- `market_calendar`
- `market_indices`
- `source_registry`
- `ingestion_runs`
- `raw_http_payloads`
- `source_documents`
- `price_daily`
- `price_intraday`
- `financial_periods`
- `financial_line_items`
- `dividends`
- `news_articles`
- `document_chunks`
- `document_embeddings`
- `daily_factors`
- `company_snapshots`
- `risk_flags`
- `valuation_bands`
- `sentiment_snapshots`
- `analysis_runs`
- `analysis_reports`
- `analysis_citations`
- `realtime_events`

Le stockage fichier en developpement peut rester local sous `storage/`, mais l'architecture doit preparer un backend S3-compatible pour la production.

## 9. Ingestion documentaire et normalisation

Pipeline canonique pour les documents :

1. decouverte du document via sources connues et recherche web ciblee si besoin ;
2. telechargement et stockage brut ;
3. calcul de checksum et traque de version ;
4. extraction texte locale avec `pymupdf` ;
5. extraction tableaux avec `camelot` ou equivalent ;
6. OCR local sur pages scannees ;
7. fallback vision uniquement si la confiance reste faible ;
8. mapping des libelles vers un dictionnaire OHADA / SYSCOA ;
9. score de confiance par valeur ;
10. file de revue manuelle pour les cas ambigus.

Le systeme ne doit jamais ecrire une valeur financiere finale sans stocker :

- la source
- la page ou l'extrait
- le niveau de confiance
- la methode d'extraction
- la date d'ingestion

## 10. Feature engine et score d'investissement

Le score est calcule hors LLM. La proposition canonique est :

```text
30% qualite_financiere
25% valorisation
15% dividende
10% croissance_et_allocation_du_capital
10% liquidite_et_marketability
 5% regime_technique
 5% sentiment_et_contexte_recent
```

Regles metier obligatoires :

- si `data_coverage < 0.60`, recommendation `DONNEES_INSUFFISANTES`
- si liquidite critique, la recommendation ne peut pas depasser `ACHAT_PRUDENT`
- si red flag comptable majeur, la recommendation ne peut pas depasser `ATTENDRE`
- le rapport separe toujours le risque de liquidite du score financier

Sorties normalisees :

- `ACHETER`
- `ACHAT_PRUDENT`
- `ATTENDRE`
- `NE_PAS_ACHETER`
- `DONNEES_INSUFFISANTES`

## 11. Knowledge engine et RAG

Choix structurel : pas de dependance obligatoire a un service d'embedding proprietaire externe.

Stack retenue :

- embeddings locaux `BAAI/bge-m3`
- `pgvector`
- recherche hybride : filtres metier + similarite vectorielle
- citations obligatoires dans toute reponse LLM

Reglage initial de chunking :

- taille cible : 500 a 900 tokens
- recouvrement : 80 a 120 tokens
- metadonnees obligatoires : ticker, annee, type de document, page, source, langue

## 12. Orchestrateur IA

Philosophie retenue : pas de ReAct libre dans le chemin critique du scoring. Le flux est deterministe.

Etapes canoniques :

1. charger le snapshot analytique
2. verifier la completude et les garde-fous
3. recuperer les preuves documentaires
4. construire un evidence pack structure
5. router vers le profil LLM adapte
6. valider la sortie sur schema et citations
7. persister JSON + Markdown + citations

Modes d'usage :

- `analysis_standard`
- `analysis_premium`
- `qa_grounded`
- `research_web`
- `realtime_explain`

Le mode `research_web` est explicitement separe et ne peut pas muter automatiquement le score d'investissement en base.

## 13. Realtime engine

Le temps reel BRVM est utile, mais secondaire par rapport a la fiabilite historique.

Conception retenue :

- polling toutes les 5 a 10 minutes
- calendrier de marche externe a la logique applicative
- calcul des anomalies en Python
- generation asynchrone d'une explication courte si necessaire
- diffusion WebSocket / SSE sans bloquer sur la reponse du LLM

Le realtime ne doit pas recalculer l'analyse fondamentale complete a chaque mouvement intraday.

## 14. Securite, observabilite et cout

Exigences minimales :

- versionner les prompts applicatifs
- tracer le fournisseur, le modele, les tokens et la latence par appel
- journaliser toute desactivation de verification SSL par source
- surveiller le taux de fallback entre modeles
- surveiller les taux de citations invalides
- proteger les routes d'administration et les jobs d'ingestion
- ne jamais exposer de secret dans le depot

## 15. Frontieres du MVP

Inclus dans le MVP :

- 15 a 20 titres prioritaires BRVM
- 10 ans de prix quotidiens
- 5 a 10 ans de fondamentaux selon disponibilite reelle
- rapport structure avec citations
- dashboard web et API
- surveillance de seance simple

Exclus du MVP :

- execution d'ordres
- conseil personnalise
- portefeuille utilisateur complexe
- voix temps reel et live agent
- dependance obligatoire a plusieurs fournisseurs externes des le jour 1
