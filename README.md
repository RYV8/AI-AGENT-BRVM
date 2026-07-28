# Agent IA d'Analyse Boursiere BRVM

Systeme d'aide a la decision pour les societes cotees a la BRVM. Le produit collecte 10 ans de donnees de marche, fondamentaux, dividendes, documents officiels et actualites afin de produire une recommandation prudente, citee et tracable.

## Source de verite

Les seuls documents a utiliser comme brief d'implementation sont :

- `ARCHITECTURE_BRVM_AGENT.md`
- `BRVM_AGENT_IA_PLAN_COMPLET.md`
- `TODO-01-Infrastructure.md` a `TODO-09-Operations-Deployment.md`

Les fichiers `todo_*.md` en minuscules sont conserves uniquement comme archives. Ils ne doivent plus servir de prompt principal pour Codex.

## Objectif metier

Pour chaque societe analysee, le systeme doit retourner :

- une recommandation parmi `ACHETER`, `ACHAT_PRUDENT`, `ATTENDRE`, `NE_PAS_ACHETER`, `DONNEES_INSUFFISANTES`
- un score global sur 100
- un niveau de confiance
- les principaux facteurs positifs
- les risques et limites de liquidite
- les preuves chiffrees et documentaires citees

## Ressource IA actuelle validee

L'audit de `Configuration.txt` et de la documentation `https://build.lewisnote.com/documentation` confirme une API compatible OpenAI sur `https://build.lewisnote.com/v1`.

Modeles verifies avec la cle actuelle :

- `gpt-5.4`
- `gpt-5.4-pro`
- `gpt-5.4-mini`
- `gpt-5.4-nano`
- `gpt-5.3-codex`
- `kimi-k2.5`
- `glm-5.1`

Contrainte observee sur cette API : le client doit demander au moins `16` tokens de sortie sur `chat/completions`.

## Strategie IA retenue

Le projet ne doit pas etre verrouille sur un seul fournisseur. L'architecture cible est multi-fournisseurs, avec une couche de routage par capacite et un chemin MVP executable des maintenant sur la ressource actuelle.

### Socle MVP immediat

- `gpt-5.3-codex` pour construire et maintenir le code.
- `gpt-5.4-mini` pour l'extraction structuree, les taches frequentes et les syntheses courtes.
- `gpt-5.4` pour la synthese standard de rapport, le Q&A expert et le long contexte.
- `gpt-5.4-nano` pour le tri, le routage et les explications tres courtes.
- `kimi-k2.5` pour les cas long contexte et documentaires volumineux.
- `glm-5.1` comme secours multilingue, non structurant.
- `BAAI/bge-m3` en local pour les embeddings et le RAG.

### Modeles externes selectionnes a ajouter

Apres recherche sur les documentations officielles d'OpenAI, Anthropic, Kimi et Google :

- `claude-sonnet-4-6` : excellent equilibre vitesse / intelligence / 1M de contexte, bon second fournisseur pour la synthese et les rapports experts.
- `claude-opus-4-7` : modele premium pour cas contestes, verification contradictoire et arbitrages complexes.
- `claude-haiku-4-5` : variante tres rapide pour classification et taches courtes.
- `gemini-2.5-pro` : fort sur raisonnement profond et cas complexes multi-documents.
- `gemini-2.5-flash` : bon prix-performance pour taches a fort volume avec raisonnement.
- `gemini-2.5-flash-lite` : option ultra-rapide pour tri multimodal bon marche.
- `gemini-2.5-flash-live` : option voix / temps reel si un assistant conversationnel audio est lance plus tard.
- `gemini deep research` : reserve a la recherche analyste, jamais dans le chemin de scoring automatique.
- `kimi-k2-thinking` et `kimi-k2-thinking-turbo` : a activer si disponibles plus tard pour les cas de raisonnement long contexte tres lourds.

## Matrice de routage recommandee

| Tache | Modele primaire | Fallback | Regle |
| --- | --- | --- | --- |
| Implementation du code | `gpt-5.3-codex` | `gpt-5.4` | Utiliser Codex par defaut pour le depot et les refactors multi-fichiers |
| Rapport standard produit | `gpt-5.4` | `claude-sonnet-4-6` | Sortie citee, evidence pack obligatoire |
| Cas premium ou faible confiance | `gpt-5.4-pro` | `claude-opus-4-7` | Reserve aux analyses complexes ou contestees |
| Extraction structuree / JSON / lots | `gpt-5.4-mini` | `gemini-2.5-flash` ou `claude-haiku-4-5` | Pour volume, vitesse et cout |
| Routage tres court / alertes | `gpt-5.4-nano` | `gemini-2.5-flash-lite` | Messages courts et decisions simples |
| Long contexte documentaire | `kimi-k2.5` | `gpt-5.4` ou `gemini-2.5-pro` | Multi-rapports, packs documentaires, gros contextes |
| Recherche web analyste | `gpt-5.4` avec `web_search` | `gemini deep research` | Jamais branche directement au score automatique |
| OCR vision de secours | `gpt-5.4` vision | `kimi-k2.5` vision | OCR local d'abord, revue manuelle si confiance faible |
| Secours multilingue | `glm-5.1` | `claude-sonnet-4-6` | Non structurant, seulement en hedge |

## Sources BRVM classees par fiabilite

Tier 1, a prioriser :

- `brvm.org` pour les cours officiels, publications et bulletins
- rapports annuels et semestriels des emetteurs
- `amf-umoa.org` pour le cadre reglementaire et certaines publications
- `bceao.int` pour le contexte monetaire et macro
- `sikafinance.com` pour l'historique de marche et les recoupements utiles

Tier 2, utile mais non officiel :

- `richbourse.com`
- `africabourse.com`
- le package R `BRVM` comme reference d'implementation et de validation secondaire

Tier 3, optionnel et fragile :

- flux RSS economiques regionaux comme `jeuneafrique.com/feed/` et `apanews.net/feed/`
- certaines sources presse soumises a challenge ou changement d'URL

Sources a retirer des dependances dures apres audit :

- `abidjan.net/rss/economie.xml` ne repond pas comme flux exploitable
- `agenceecofin.com/rss/actualites` est challenge / instable dans l'environnement audite

## Architecture produit cible

Pipeline canonique :

```text
Collecte brute -> Normalisation et controles -> Facteurs et score Python ->
Base de connaissance -> Orchestrateur IA -> API FastAPI -> Dashboard Next.js
```

Principes non negociables :

- Le scoring financier est deterministe et code en Python. Aucun LLM ne calcule les ratios finaux.
- Toute affirmation du rapport doit etre reliee a une source stockee et citee.
- Le web search n'est autorise que pour un mode recherche analyste, jamais pour modifier le score automatique.
- Le temps reel BRVM est une surveillance de seance par polling, pas du tick-by-tick.
- Les horaires de marche sont externalises en configuration et calendrier, pas durcis dans plusieurs fichiers contradictoires.
- Le projet doit rester exploitable si un fournisseur LLM devient indisponible.

## Ordre d'execution recommande pour Codex

1. `TODO-01-Infrastructure.md`
2. `TODO-02-Data-Collection.md`
3. `TODO-03-Analysis-Modules.md`
4. `TODO-04-Sentiment-RAG.md`
5. `TODO-06-Agent-Orchestrator.md`
6. `TODO-07-API-Backend.md`
7. `TODO-08-Frontend-Dashboard.md`
8. `TODO-05-Realtime-Engine.md`
9. `TODO-09-Operations-Deployment.md`

## Avertissement legal

Le produit est un systeme d'aide a la decision. Il ne doit jamais etre presente comme un conseil en investissement personnalise ni comme un moteur d'execution automatique d'ordres.

## Operations et deploiement

Les elements TODO-09 sont centralises sous `ops/`:

- environnements: `ops/environments/`
- observabilite: `ops/observability/sql/`
- evals: `ops/evals/`
- runbooks incidents et backup/restore: `ops/runbooks/`
- deploiement staging: `ops/deployment/staging.md`

Le CI/CD est defini dans `.github/workflows/`.

### Gate de readiness operationnel

Avant toute release staging ou prod, executer le gate complet (`scripts/run_ops_readiness_check.py`):

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend native
```

Le gate verifie dans l'ordre: connectivite DB (Supabase pooler :6543), couverture donnees, regression QA, dataset QA et dry-run incremental. **La validation DB necessite un projet Supabase actif**; en developpement local sans DB distante, utiliser `--skip-db-preflight`. Detail complet: `ops/README.md`.

### Banque d'evaluation metier (offline)

Pour construire ou regenerer la banque de questions d'evaluation BRVM (ne necessite pas de DB):

```bash
.venv/bin/python scripts/build_eval_question_bank.py --limit 80
```

Artefacts: `storage/analytics/evals/brvm_eval_bank.jsonl` et `brvm_eval_manifest.json`. Une revue humaine est obligatoire avant usage comme reference de fine-tuning. Detail: `ops/evals/README.md`.

## Demarrage rapide TODO-01

Prerequis locaux minimaux : `python3`, `node`, `npm`, `docker`, `docker compose`.

### Lancer en local (sans docker)

```bash
cd brvm_project/backend
python3 -m pip install -e .[dev,embeddings,ocr]
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

```bash
cd brvm_project/frontend
npm install
npm run dev -- --hostname 0.0.0.0 --port 3000
```

### Lancer avec compose

```bash
cd brvm_project
docker compose up --build
```

### Base distante recommandee : Supabase

Le backend supporte directement une base PostgreSQL managée type Supabase.

Points pratiques :

- `DATABASE_URL` est utilisee par l'application en mode async SQLAlchemy
- `ALEMBIC_DATABASE_URL` est utilisee par Alembic pour les migrations sync
- si `SUPABASE_DATABASE_URL` est renseignee et que `DATABASE_URL` reste absente/default, l'application l'utilise sans dependre de `postgres` en local
- si `SUPABASE_DIRECT_URL` est renseignee et que `ALEMBIC_DATABASE_URL` reste absente/default, Alembic l'utilise pour les migrations
- les URLs `postgresql://...` sont converties automatiquement vers `postgresql+asyncpg://...` et `postgresql+psycopg://...`
- en mode Supabase, ne copie pas un `DATABASE_URL` Docker local dans l'env de prod/staging, sinon il prendra le dessus sur `SUPABASE_DATABASE_URL`

Exemple minimal :

```env
# pooler pgBouncer, port :6543 (transaction mode) — runtime applicatif
SUPABASE_DATABASE_URL=postgresql://postgres.<project-ref>:<password>@aws-0-eu-west-3.pooler.supabase.com:6543/postgres?sslmode=require
# host direct, port :5432 — migrations Alembic uniquement
SUPABASE_DIRECT_URL=postgresql://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres?sslmode=require
```

Le port **:6543** est celui du pooler pgBouncer de Supabase (mode transaction); le port **:5432** est la connexion directe utilisee par Alembic. Ne pas les inverser. Voir `ops/environments/README.md` pour le detail.

Commande type pour migrer :

```bash
cd brvm_project/backend
alembic upgrade head
```

Si tu lances le backend hors Docker sans ces variables, la valeur par defaut `@postgres:5432` ne marchera pas, car `postgres` est un hostname reserve au reseau Compose.

### Verifications minimales

```bash
cd brvm_project
python3 -m compileall backend
cd backend && pytest
```

Gate operationnel complet (necessite DB Supabase active) — voir `ops/README.md`:

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend native
```

Check offline uniquement (dataset QA, sans DB):

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --skip-db-preflight --skip-qa --skip-incremental
```
