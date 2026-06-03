# Plan de production video BRVM

Ce document fige la preparation avant toute generation audio/video.
Il sert de pont entre les scripts rediges et la production finale.

## Objectif

- garder la coherence pedagogique de bout en bout
- produire les videos sans retoucher le fond des cours
- separer clairement la preparation, l'audio et la video
- conserver un vocabulaire simple et BRVM-specifique

## Sources de verite

La production doit toujours partir de ces fichiers:

- `docs/academie/commun/fiche_pedagogique_modele.md`
- `docs/academie/commun/format_production_audio_video.md`
- `docs/academie/commun/glossaire_brvm.md`
- `docs/academie/commun/modele_cas_pratique.md`
- `docs/academie/commun/modele_quiz.md`
- `docs/academie/commun/profil_investisseur_simple.md`
- `docs/academie/commun/roadmap_execution.md`
- `docs/academie/debutant/scripts.md`
- `docs/academie/intermediaire/scripts.md`
- `docs/academie/expert/scripts.md`

## Regles non negociables

1. Une lecon = une idee principale.
2. Une video suit toujours la meme logique: ouverture, schema, lecture guidee, exemple BRVM, erreur a eviter, conclusion.
3. Le bloc audio ne contient que la voix off.
4. Le bloc video ne reprend que les indications visuelles et pedagogiques.
5. Aucun lot ne part en generation si le contenu n'est pas valide.
6. On produit toujours dans cet ordre: debutant, puis intermediaire, puis expert.

## Ordre de production par niveau

### Niveau debutant

- Batch D1: cours 1, lecons 1 a 5
- Batch D2: cours 2, lecons 6 a 10

### Niveau intermediaire

- Batch I1: cours 1, lecons 1 a 4
- Batch I2: cours 1, lecons 5 a 8
- Batch I3: cours 2, lecons 9 a 12

### Niveau expert

- Batch E1: cours 1, lecons 1 a 4
- Batch E2: cours 1, lecons 5 a 7
- Batch E3: cours 2, lecons 8 a 12
- Batch E4: cours 2, lecons 13 a 15

## Taille cible d'un lot

- 3 a 5 lecons pour un lot standard
- jusqu'a 6 lecons si les lecons sont courtes et homogenees
- moins si une lecon est longue, technique ou sensible

## Dossier standard attendu pour chaque lot

Chaque lot doit etre traite comme un petit dossier autonome.

### 1. Verrouillage du contenu

- titre final de chaque lecon
- objectif unique de la lecon
- message principal en une phrase
- schema central valide
- exemple BRVM valide
- erreur a eviter valide
- conclusion valide

### 2. Bloc audio

- voix off prete a enregistrer
- texte fluide, direct et sans mise en scene
- duree cible coherente avec la lecon
- aucune note visuelle dans le bloc audio

### 3. Bloc video

- visuel d'ouverture
- schema a l'ecran
- lecture guidee du schema
- exemple BRVM
- erreur a eviter
- conclusion
- indication claire des elements a montrer a l'ecran

### 4. Supports pedagogiques

- debutant: fiches reflexes, exercices guides, quiz final
- intermediaire: analyse rapide, watchlist, note d'investissement, cas pratiques, modele de these, quiz final
- expert: suivi portefeuille, cas avances, modele de portefeuille, tests de resistance, quiz final

## Controle qualite avant generation

### Gate 1 - Cohérence pedagogique

- une seule idee par lecon
- le schema explique vraiment l'idee
- l'exemple BRVM illustre le point sans le noyer
- l'erreur a eviter est differente de l'exemple

### Gate 2 - Langage et lisibilite

- mots simples
- jargon explique ou absent
- titres clairs pour un public grand public
- aucune ambiguite sur la decision a prendre

### Gate 3 - Separation audio / video

- le bloc audio peut etre lu seul
- le bloc video peut etre converti en storyboard seul
- aucune instruction de tournage dans la voix off
- aucune phrase de narration dans les consignes visuelles

### Gate 4 - Cohérence documentaire

- le programme du niveau correspond aux scripts
- les supports du niveau sont a jour
- le glossaire couvre les termes utilises
- le README du niveau reste synchronise

### Gate 5 - Packaging final

- nommage uniforme des lots
- ordre des lecons respecte
- aucun fichier manquant
- aucun TODO de contenu avant generation

## Nommage recommande

Pour les exports de production, utiliser une structure simple et stable:

- `debutant_D1_L01_...`
- `debutant_D2_L10_...`
- `intermediaire_I1_L01_...`
- `expert_E4_L15_...`

Le nom doit toujours contenir:

- le niveau
- le lot
- le numero de lecon
- un slug court du titre

## Handoff vers la generation video

La generation video ne commence qu'apres validation d'un lot complet.

Quand un lot est pret, on prepare seulement ces elements:

- le texte audio final
- le storyboard video final
- la liste des schemas a afficher
- la liste des exemples BRVM a montrer
- la liste des erreurs a surligner
- la checklist de rendu

Tant que ces elements ne sont pas valides, on ne lance pas la generation.

## Definition de pret

Un lot est pret quand toutes les conditions suivantes sont remplies:

1. le programme est coherent avec les scripts
2. les supports pedagogiques du niveau sont disponibles
3. les blocs audio et video sont separes
4. les schemas et exemples sont compris sans ambiguite
5. la nomenclature est uniforme
6. le lot a une validation finale avant rendu

## Statut du projet

- Les contenus pedagogiques sont figes pour les trois niveaux.
- Les supports communs sont en place.
- La production video reste la derniere etape a lancer.
