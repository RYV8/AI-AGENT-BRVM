# Plan de montage V2 - Debutant D1 L01 - L'ecosysteme BRVM

## Objectif du montage

Assembler une lecon de formation premium ou l'apprenant voit le circuit se construire sous ses yeux. La video ne doit pas ressembler a une presentation statique: chaque acteur est illustre, chaque transition est montree par une fleche ou un jeton d'ordre.

## Outil de rendu actuel

Prototype executable: `scripts/render_academy_pilot_video.py`.

Ce script doit produire:

- fonds image ou clips Sora 2;
- overlays de titres, pictogrammes, cartes et fleches rendus par code;
- animations progressives pour les blocs, listes, exercice et schema;
- audio final ou audio de secours;
- miniature et sous-titres.

Option future recommandee: Remotion, pour industrialiser les 37 lecons avec les memes composants animes.

## Timeline V2

### 0:00-0:25 - Hook

- Asset: clip Sora 01 ou image 01 avec zoom lent.
- Overlay titre: `Avant d'acheter, comprenez le circuit`.
- Question secondaire: `Ou va votre ordre ?`.
- Animation: apparition du titre, fleche lumineuse partant de la tablette.

### 0:25-0:55 - Phrase memoire

- Asset: fond neutre ou clip conclusion sans texte.
- Overlay schema horizontal:

```text
Investisseur -> SGI -> BRVM -> DC/BR
```

- Animation: blocs un par un, fleches dessinees, pulse sur le bloc actif.

### 0:55-1:55 - Investisseur

- Asset: image 01.
- Overlay bloc `1. L'investisseur decide`.
- Pictogramme personne + carnet.
- Liste courte animee:
  - `Objectif`
  - `Horizon`
  - `Montant`
  - `Prix limite`

### 1:55-3:15 - SGI

- Asset: image 02 ou clip Sora 02.
- Overlay bloc `2. La SGI transmet`.
- Pictogramme bureau/conseiller.
- Mini schema anime:

```text
Compte titres -> Ordre -> Transmission -> Suivi
```

- Point de vigilance: `Les frais comptent. Le suivi aussi.`

### 3:15-4:35 - BRVM

- Asset: image 03 ou clip Sora 03.
- Overlay bloc `3. La BRVM organise`.
- Pictogramme batiment institutionnel.
- Mini grille controlee:
  - `Cours`
  - `Volumes`
  - `Seances`
  - `Avis officiels`
- Phrase: `Elle organise le marche. Elle ne supprime pas le risque.`

### 4:35-5:35 - DC/BR

- Asset: image 04 ou clip Sora 04.
- Overlay bloc `4. Le DC/BR finalise`.
- Pictogramme registre/conservation.
- Mini schema:

```text
Transaction executee -> Reglement-livraison -> Conservation
```

### 5:35-6:55 - Exemple BRVM

- Asset: fond neutre + schema anime.
- Avertissement discret: `Exemple pedagogique, pas une recommandation`.
- Jeton d'ordre qui traverse:

```text
Investisseur -> SGI -> BRVM -> DC/BR -> Titre conserve
```

### 6:55-7:55 - Erreur a eviter

- Asset: split screen code.
- Gauche: `Achat direct informel` avec croix.
- Droite: `Marche organise` avec validation.
- Rappels: `Intermediaire agree`, `Regles de cotation`, `Avis d'operation`.

### 7:55-8:45 - Mini exercice

- Asset: cartes animees par code.
- Depart: `BRVM`, `Investisseur`, `DC/BR`, `SGI`.
- Pause de reflexion.
- Correction:

```text
Investisseur -> SGI -> BRVM -> DC/BR
```

### 8:45-fin - Conclusion

- Asset: clip Sora 05 ou fond schema.
- Phrase finale en grand:

```text
Vous decidez.
La SGI transmet.
La BRVM organise.
Le DC/BR finalise.
```

- Fin: `Prochaine lecon: Lire une cotation`.

## Sous-titres

- Generer `fr.srt` depuis le script audio final apres production de la voix.
- Relire manuellement les sigles.
- Ne pas faire depasser deux lignes par sous-titre.
- Eviter plus de 42 caracteres par ligne si possible.

## Mixage audio

- Normaliser la voix a -16 LUFS en production finale.
- Musique de fond optionnelle: tres basse, -28 a -32 LUFS, sans voix ni melodie intrusive.
- Effets sonores: tres discrets, uniquement pour apparitions de blocs ou validation de l'exercice.

## Miniature

Fond: image 05.

Texte ajoute au montage:

```text
Comprendre la BRVM
Le circuit d'un ordre
```

Badge:

```text
Debutant - Lecon 1
```

## Variante verticale

Pour la version 9:16:

- placer le schema en colonne;
- garder les textes a 3-5 mots par ligne;
- utiliser des plans serres;
- supprimer les listes longues;
- extraire une version courte de 60 secondes.
