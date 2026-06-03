# TODO-08 - Frontend dashboard Next.js

## Mission

Construire une interface claire et convaincante pour lire une recommendation BRVM, comprendre les risques, explorer les preuves et suivre la seance sans produire un dashboard generique sans personnalite.

## Ownership

Ce lot possede :

- `frontend/src/app/*`
- `frontend/src/components/*`
- `frontend/src/lib/*`
- le design system local du projet

## Direction visuelle imposee

Le rendu doit ressembler a un dossier d'analyse financier africain serieux, pas a un template SaaS interchangeable.

Direction recommandee :

- titrage editorial sobre et affirmatif
- palette chaude et institutionnelle : sable, vert profond, cuivre, noir casse
- contraste fort sur les scores et les avertissements
- pages mobiles et desktop propres
- aucune dependance au look violet / blanc standard

Typographies recommandees : une serif editoriale pour les titres et une sans lisible pour les donnees. Eviter les stacks generiques par defaut.

## Pages minimales

- tableau de bord marche
- page detail d'un ticker
- comparaison multi-titres
- espace rapport et citations
- interface Q&A grounded
- vue alertes temps reel

## Travaux a realiser

1. Construire un shell d'application Next.js propre avec navigation simple.
2. Mettre en avant le trio `score / recommendation / conviction` des l'entree.
3. Rendre visibles les limitations et les risques de liquidite, pas seulement les points positifs.
4. Afficher les citations et extraits documentaires comme elements consultables.
5. Integrer les graphiques de prix et evenements de marche sans surcharge visuelle.
6. Ajouter streaming ou etat de progression lors d'une analyse longue.
7. Rendre la comparaison multi-titres lisible sur mobile et desktop.
8. Construire une UX Q&A qui rappelle toujours le contexte du ticker et les limites de l'analyse.

## Regles produit

- la recommendation ne doit jamais etre plus mise en avant que ses risques et limitations
- les montants doivent etre affiches en FCFA
- les donnees partielles doivent etre visibles, pas masquees
- le realtime reste secondaire par rapport au coeur analytique

## Livrables minimaux

- dashboard marche
- page ticker detaillee
- comparaison
- vue chat / Q&A grounded
- composants de score, recommendation, risques, citations, graphique

## Criteres d'acceptation

- Le frontend permet de comprendre une analyse sans lire du JSON brut.
- Les preuves et limitations sont visibles sans clics excessifs.
- L'interface reste exploitable sur mobile.
- Le style visuel est coherent et non interchangeable.

## Hors perimetre

- auth complexe
- theme builder
- personnalisation utilisateur avancee

## Rapport de fin attendu

Fournir :

- les pages et composants crees
- la direction visuelle retenue
- les flux relies a l'API
- les points restants en stub
