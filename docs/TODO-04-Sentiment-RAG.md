# TODO-04 - Sentiment, RAG et base de connaissance

## Mission

Rendre les documents et actualites interrogeables avec citations, tout en produisant un signal de contexte recent utilisable par le moteur analytique et l'orchestrateur.

## Ownership

Ce lot possede :

- `backend/app/knowledge/*`
- `backend/app/sentiment/*` ou equivalent
- `document_chunks`, `document_embeddings`, `news_articles`, `sentiment_snapshots`

## Choix architecturaux figes

- embeddings locaux `BAAI/bge-m3`
- stockage des vecteurs dans `pgvector`
- recherche hybride : filtres metier + recherche vectorielle
- citations obligatoires dans toute reponse LLM

## Travaux a realiser

1. Implementer le pipeline de chunking pour PDF, communiques et articles.
2. Indexer les chunks avec metadonnees minimales : ticker, source, annee, type, langue, page, date, checksum document.
3. Construire un retriever hybride pour l'orchestrateur et le Q&A.
4. Mettre en place le pipeline de sentiment sur actualites BRVM.
5. Distinguer trois etapes de traitement news :
   - tri de pertinence et deduplication
   - classification rapide / sentiment simple
   - synthese narrative courte par lot
6. Utiliser des modeles rapides seulement pour les cas ambigus ou a valeur ajoutee : `gpt-5.4-mini`, `gpt-5.4-nano`, plus tard `claude-haiku-4-5` ou `gemini-2.5-flash`.
7. Produire un `sentiment_snapshot` par societe et une vue marche agregee.
8. Exposer une API interne de recherche citee pour l'orchestrateur.

## Regles de traitement documentaire

- taille cible d'un chunk : 500 a 900 tokens
- overlap : 80 a 120 tokens
- toute citation doit permettre de remonter au document source et a la page quand elle existe
- les documents de faible confiance ne doivent pas etre promus comme evidence forte

## Regles pour le sentiment

- Le sentiment ne doit peser que faiblement dans le score final.
- Les actualites presse doivent rester un contexte, pas une verite comptable.
- Les sources fragiles doivent recevoir un poids de confiance inferieur.
- Les articles hors sujet ou trop generiques doivent etre exclus en amont.

## Livrables minimaux

- pipeline de chunking et d'indexation
- retriever hybride testable
- tables de chunks, embeddings et citations
- pipeline de sentiment et snapshots par societe
- tests de retrieval et de filtrage par metadonnees

## Criteres d'acceptation

- Une question metier sur une societe retourne des passages cites et filtres correctement.
- Le systeme peut retrouver un extrait de rapport annuel par ticker et annee.
- Les actualites dedoublonnees et non pertinentes sont filtrees avant synthese.
- Les embeddings restent locaux au projet.

## Hors perimetre

- chatbot final
- logique complete de recommendation
- recherche web ouverte non bornee

## Rapport de fin attendu

Fournir :

- le schema de chunking retenu
- les metadonnees indexees
- les modeles utilises pour le tri et la synthese de sentiment
- les tests de retrieval executes
