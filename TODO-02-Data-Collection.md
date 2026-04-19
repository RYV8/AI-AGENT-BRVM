# TODO-02 - Collecte des donnees et stockage brut

## Mission

Construire une couche d'ingestion fiable pour recuperer prix, documents, annonces et contexte macro BRVM sans perdre la provenance ni la possibilite d'audit.

## Ownership

Ce lot possede :

- `backend/app/ingestion/*`
- `backend/app/db/models` lies a l'ingestion
- `scripts/backfill_*`
- la logique de stockage brut sous `storage/raw/`

## Sources a implementer en priorite

Tier 1 :

- `brvm.org`
- pages societes / publications des emetteurs
- `amf-umoa.org`
- `bceao.int`
- `sikafinance.com`

Tier 2 :

- `richbourse.com`
- `africabourse.com`
- script de validation secondaire inspire du package R `BRVM`

Tier 3 :

- `jeuneafrique.com/feed/`
- `apanews.net/feed/`
- autres sources presse uniquement si elles passent la validation d'acces

## Travaux a realiser

1. Creer un `SourceRegistry` avec pour chaque source : domaine, tier, type, regles de rate limit, politique SSL, parser, priorite, statut actif.
2. Implementer les collecteurs principaux :
   - cours officiels et publications BRVM
   - historique SikaFinance
   - decouverte et telechargement de PDF d'emetteurs
   - publications AMF-UMOA
   - contexte macro BCEAO
   - RSS / presse optionnelle
3. Stocker chaque payload brut avec checksum, URL, horodatage, statut HTTP, headers utiles et taille.
4. Introduire `ingestion_runs`, `raw_http_payloads`, `source_documents` et les liens vers les artefacts physiques.
5. Implementer des scripts de backfill pour :
   - univers des societes
   - 10 ans de prix journaliers
   - decouverte documentaire par societe et par annee
6. Ajouter une routine de recherche web ciblee pour retrouver des documents manquants uniquement sur des domaines de confiance : BRVM, AMF-UMOA, site emetteur, communiques officiels.
7. Journaliser proprement les erreurs de collecte, pages manquantes et ecarts entre sources.
8. Introduire un mecanisme de cache ou reprise pour ne pas retelecharger inutilement les memes documents.

## Regles d'implementation

- Toute donnee de marche ou document doit d'abord etre persiste en brut avant normalisation.
- Les collecteurs doivent respecter les sources : retry borne, backoff, delai minimal, concurrence limitee.
- Les sources fragiles ne doivent jamais bloquer l'ingestion des sources canoniques.
- Les documents introuvables doivent etre traces dans une file de gaps plutot qu'ignores.
- Le crawler de recherche web doit etre strictement borne a une allowlist de domaines.
- Les particularites TLS de `brvm.org` et `amf-umoa.org` doivent etre gerees par configuration de source, avec journalisation.

## Controles qualite obligatoires

- validation de plage de dates
- detection de doublons par checksum
- coherence minimale OHLCV
- detection de volumes nuls mais acceptes sur BRVM
- classification `official`, `semi_official`, `secondary`, `news`
- score de confiance de la source

## Livrables minimaux

- source registry versionne
- collecteurs BRVM et SikaFinance fonctionnels
- pipeline de telechargement documentaire
- scripts de backfill
- tables de suivi d'ingestion
- jeu de tests sur parseurs et validations

## Criteres d'acceptation

- Le systeme sait backfiller un sous-univers MVP de 15 a 20 titres.
- Chaque prix et document a une trace de provenance.
- Les URLs obsoletes historiques sont remplacees par des sources validees ou marquees comme fragiles.
- Les echec d'ingestion sont visibles et rejouables.
- Les gaps documentaires par annee et par societe sont explicitement listes.

## Hors perimetre

- extraction semantique des PDF
- calcul du score d'investissement
- generation de rapports LLM

## Rapport de fin attendu

Fournir :

- la liste des sources actives par tier
- les jobs de backfill disponibles
- les limites et sites encore fragiles
- les donnees reelles deja chargees dans l'univers MVP
