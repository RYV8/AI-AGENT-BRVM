# TODO-05 - Moteur de veille de seance BRVM

## Mission

Implementer une surveillance de seance BRVM a faible frequence pour remonter des evenements utiles sans transformer le produit en plateforme de trading haute frequence.

## Ownership

Ce lot possede :

- `backend/app/realtime/*`
- `price_intraday`, `realtime_events`, `alert_dispatches`
- la diffusion WebSocket / SSE des evenements de marche

## Travaux a realiser

1. Construire un `MarketSessionService` base sur `market_calendar` et la configuration timezone, sans horaires durcis dans le code metier.
2. Implementer un poller intraday sur sources officielles et sources de secours approuvees.
3. Stocker les snapshots intraday avec horodatage explicite.
4. Implementer un moteur deterministe d'anomalies : variation prix, volume, premier echange, breakouts simples, variations anormales versus moyenne recente.
5. Produire des evenements standards avec severite, message court, ticker, timestamp et contexte minimal.
6. Ajouter une explication LLM courte et asynchrone pour certains evenements, via un profil rapide de type `route_short` ou `extract_fast`.
7. Diffuser les evenements vers API / WebSocket sans bloquer sur le LLM.
8. Introduire un mecanisme de desactivation propre hors horaires de marche.

## Regles metier

- Le temps reel ne recalcule pas l'analyse fondamentale complete.
- Une alerte intraday n'update pas seule la recommendation long terme.
- Les evenements doivent rester interpretables par un decideur humain.
- Les seuils doivent etre centralises et facilement ajustables.

## Regles de performance

- polling cible : toutes les 5 a 10 minutes
- mise en cache des derniers snapshots
- pas de dependance a un streaming externe non confirme

## Livrables minimaux

- service de calendrier de marche
- poller intraday
- moteur d'anomalies
- diffusion temps reel backend
- schema d'evenement standardise

## Criteres d'acceptation

- Le moteur sait distinguer marche ouvert / ferme via configuration.
- Les evenements sont generes sans crash si le LLM d'explication est indisponible.
- Les seuils prix / volume sont testes.
- Les horodatages sont coherents en timezone `Africa/Abidjan`.

## Hors perimetre

- tick-by-tick
- execution d'ordres
- pricing derivatif

## Rapport de fin attendu

Fournir :

- les seuils d'anomalie retenus
- le schema d'evenement diffuse
- la frequence de polling
- les tests ou simulations executes
