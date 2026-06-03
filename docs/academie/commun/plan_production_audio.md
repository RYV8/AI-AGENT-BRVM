# Plan de production audio BRVM

Ce document fixe la methode de production des voix off avant toute generation finale.
Il sert a obtenir un rendu naturel, clair et stable sur toute l'academie.

## Objectif

- produire une voix humaine, claire et agreable a ecouter
- garder une diction simple, vivante et professionnelle
- donner une sensation de formation orale, pas de lecture neutre
- respecter le contenu pedagogique sans ajouter de bruit inutile
- preparer un audio reutilisable pour plusieurs niveaux

## Principe de base

L'audio ne doit pas sonner comme une lecture mecanique.
Il doit ressembler a un formateur calme qui explique a l'oral:

- rythme regulier
- petites pauses naturelles
- phrases courtes
- emphase legere sur les mots importants
- articulation nette des sigles BRVM, SGI et DC/BR

## Ce que l'on vise

### Voix

- voix principale unique par academie ou par grand bloc
- ton humain, stable, rassurant
- ni trop rapide, ni trop lent
- pas de voix monotone

### Diction

- mots simples et bien detaches
- sigles prononces toujours de la meme maniere
- noms propres et termes techniques prepares a l'avance

### Rythme

- pause courte apres une idee importante
- pause plus nette avant un exemple BRVM
- respiration suggeree par le phrasé, pas par des effets artificiels
- pas de mot de mise en scene a lire a voix haute comme "Pause"

### Style oral attendu

- parler comme un formateur qui accompagne l'etudiant
- poser parfois une question courte avant de repondre
- utiliser des relances simples: "regardez", "retenez", "ensuite", "prenons un exemple"
- alterner phrases courtes et phrases un peu plus longues pour eviter la monotonie
- annoncer clairement les transitions entre schema, exemple et conclusion
- utiliser la ponctuation pour creer les pauses naturelles

## Synchronisation avec les visuels

La voix doit suivre le storyboard par blocs.

Chaque lecon doit etre decoupee en beats lisibles pour le storyboard, mais l'audio doit rester un bloc unique par lecon dans la plupart des cas.

1. accroche
2. schema central
3. lecture guidee du schema
4. exemple BRVM
5. erreur a eviter
6. conclusion

Pour chaque beat:

- une seule idee principale
- une seule image dominante a l'ecran
- une transition orale explicite vers le beat suivant
- aucune surcharge de mots pendant le changement de visuel
- le texte oral ne doit pas nommer les pauses ou les transitions techniques

### Regle de production recommandee

- generer un seul master audio par lecon dans la plupart des cas
- ne separer l'audio qu'en 2 ou 3 sections si la lecon est tres longue ou techniquement delicate
- garder le meme profil de voix, la meme vitesse et le meme ton sur toute l'academie
- utiliser les beats comme repere de montage, pas comme obligation de decoupage audio

Cette methode preserve l'unite de la voix tout en gardant un storyboard tres clair.

## Ordre de travail

1. Verrouiller le script final de la lecon.
2. Nettoyer la version audio pour enlever toute consigne visuelle.
3. Marquer les coupures naturelles de phrase.
4. Generer un premier test audio sur une lecon simple.
5. Ecouter et corriger le rythme, la diction et les transitions.
6. Valider la voix avant de lancer les lots du niveau entier.

## Parametres de qualite a surveiller

### Naturel

- la voix doit paraitre humaine a l'oreille
- les debuts et fins de phrase ne doivent pas etre secs
- le flux ne doit pas etre robotique

### Pedagogie

- les definitions doivent etre nettes
- les exemples doivent etre poses avec suffisamment de respiration
- les transitions doivent guider l'etudiant sans le brusquer

### Confort d'ecoute

- pas de surcharge d'information dans une meme phrase
- pas de variations inutiles de vitesse
- pas d'accentuation excessive
- pas de bruit parasite

## Test pilote recommande

Le premier test doit se faire sur une lecon simple du niveau debutant, en audio continu.
Choix recommande:

- `L'ecosysteme BRVM`

Pourquoi:

- le contenu est court et structure
- les sigles a prononcer sont connus
- le test permet de valider le ton, le rythme et la lisibilite
- le schema est simple et peut suivre la voix sans rupture
- la lecon se prete bien a un storyboard en 4 a 6 beats sans casser la voix

## Unicite de la voix

La voix est un asset de marque.

Regles:

- une voix principale unique pour toute l'academie, ou au minimum pour chaque langue
- meme style de voix sur tout un niveau
- meme description de voix dans l'API pour tous les episodes d'un meme bloc
- pas de changement de voix entre les lecons sauf decision volontaire

Le relief doit venir du texte, du rythme et des pauses, pas d'un changement constant de voix.

## Grille de validation du test

Le test audio est valide si l'on peut dire oui a ces points:

1. La voix est facile a ecouter.
2. Les mots techniques sont compréhensibles.
3. Le rythme aide la comprehension.
4. Les pauses sont naturelles.
5. L'audio donne envie d'ecouter la suite.
6. La voix semble guider l'etudiant et pas seulement lire un texte.
7. Les transitions permettent d'aligner facilement les visuels.

## Choix du moteur audio

### Priorite 1 - Voix design

Utiliser `afri-voice-design` pour les lecons, avec une description de voix precise.

Description type:

- voix masculine ou feminine selon la ligne choisie
- ton de formateur humain
- chaleureux mais professionnel
- energique sans exciter
- clair, rassurant, pedagogique
- pauses naturelles

### Priorite 2 - TTS standard

Utiliser `afri-voice-tts` si l'on veut une synthese simple et rapide.

### Priorite 3 - Clonage vocal

Utiliser `afri-voice-clone` seulement si une voix de reference a ete validee pour toute l'academie.

## Regle de pilotage du ton

La description de la voix doit toujours rappeler que l'audio n'est pas une lecture neutre.
Elle doit eviter ces travers:

- ton plat
- vitesse trop egale
- absence de respiration
- manque d'implication pedagogique

La meilleure forme est celle d'un formateur qui accompagne l'etudiant, pas celle d'une machine qui recite.

## Passage a la production

Quand le test pilote est valide, on passe par lot:

- debutant
- intermediaire
- expert

Chaque lot suit la meme logique de preparation, de generation puis de controle.
