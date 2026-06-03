# Pipeline executable - Production d'une lecon video

Ce pipeline est a suivre pour chaque lecon, dans cet ordre.

## Phase 0 - Preparation

Objectif: verifier que la lecon a une base pedagogique saine.

Entrees:

- programme du niveau;
- script du niveau;
- supports existants;
- glossaire commun;
- modele de quiz.

Sortie:

- decision de produire la lecon;
- slug final;
- dossier de production cree.

Checklist:

- [ ] Le titre est clair.
- [ ] La lecon porte une seule idee principale.
- [ ] L'exemple BRVM est prudent.
- [ ] La lecon est dans le bon lot.

## Phase 1 - Dossier de production

Creer le dossier:

```text
docs/academie/production/<niveau>_<lot>_L<numero>_<slug>/
```

Fichiers attendus:

```text
manifest.md
01_script_audio_elevenlabs.md
02_storyboard.md
03_prompts_generation.md
04_plan_montage.md
05_quiz_validation.md
06_checklist_qualite.md
```

## Phase 2 - Script oral

Objectif: transformer le script pedagogique en vraie voix off.

Regles:

- phrases courtes;
- transitions naturelles;
- pas de consigne visuelle dans l'audio;
- pas de promesse de gain;
- exemples presentes comme pedagogiques;
- rappel de prudence quand une action est citee.

Sortie:

- texte pret pour ElevenLabs;
- dictionnaire de prononciation si necessaire.

## Phase 3 - Storyboard

Objectif: decouper la video en scenes simples.

Chaque scene doit indiquer:

- duree cible;
- role pedagogique;
- visuel principal;
- texte controle a l'ecran;
- asset image ou clip attendu;
- animation necessaire.

Sortie:

- storyboard complet;
- version courte possible pour marketing.

## Phase 4 - Prompts de generation

Objectif: preparer les prompts pour les outils generatifs.

Prompts requis:

- prompt ElevenLabs;
- prompts gpt-image-2 pour images fixes;
- prompts Sora 2 pour clips courts;
- prompts de relance si resultat insuffisant.

Regle:

- pas de texte lisible dans les images ou clips;
- pas de logos;
- pas de chiffres financiers generes;
- pas de tickers ou noms non controles;
- laisser de l'espace pour les overlays.

## Phase 5 - Generation audio

Objectif: produire la voix off master.

Actions:

1. Envoyer le script a ElevenLabs.
2. Ecouter le rendu complet.
3. Verifier la prononciation des sigles.
4. Corriger le texte si la voix sonne trop lue.
5. Exporter le master.
6. Normaliser le volume.

Sorties attendues:

```text
audio/voiceover_master.wav
audio/voiceover_master_normalized.wav
```

## Phase 6 - Generation images et clips

Objectif: produire les assets visuels.

Actions:

1. Generer les images fixes.
2. Generer les clips courts.
3. Rejeter tout asset avec texte parasite.
4. Rejeter tout asset trop publicitaire ou trop charge.
5. Nommer les fichiers proprement.

Sorties attendues:

```text
images/*.png
video_clips/*.mp4
```

## Phase 7 - Montage controle

Objectif: assembler la video avec exactitude.

Actions:

1. Importer audio, images et clips.
2. Ajouter schemas, titres, labels et fleches par code ou editeur.
3. Ajouter les sous-titres.
4. Ajouter le mini exercice.
5. Exporter la version 16:9.
6. Exporter la miniature.
7. Preparer une version courte verticale si necessaire.

Sorties attendues:

```text
exports/<slug>.mp4
exports/<slug>_vertical.mp4
exports/<slug>_thumbnail.png
subtitles/fr.srt
```

## Phase 8 - Controle qualite

Objectif: decider si la video est publiable.

Controle:

- pedagogie;
- exactitude;
- audio;
- image;
- montage;
- lisibilite mobile;
- packaging marche.

Decision:

- publier;
- corriger audio;
- corriger visuels;
- corriger montage;
- reprendre le script.

## Phase 9 - Integration produit

Objectif: relier la video au parcours dans l'application.

Actions:

- placer l'URL video finale;
- relier support PDF;
- relier quiz;
- verifier progression;
- verifier page lecon;
- verifier miniature.

## Phase 10 - Retrospective de lot

Objectif: ne pas repeter les erreurs.

Apres chaque lot:

- lister les assets reutilisables;
- noter ce qui a ralenti;
- ameliorer les templates;
- figer les choix valides;
- passer au lot suivant seulement si le standard reste bon.
