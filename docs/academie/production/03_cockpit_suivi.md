# Cockpit de suivi - Production Academie BRVM

Ce fichier sert de point de reprise rapide.

## Etat global

| Zone | Statut | Note |
| --- | --- | --- |
| Contenus pedagogiques | fait | Les scripts des 3 niveaux existent. |
| Supports Markdown | fait | Les supports sont dans `frontend/public/academy/resources`. |
| PDF pilote | fait | `fondations-brvm-v4.pdf` existe. |
| Couvertures | fait | Images de niveaux, cours et lecons disponibles. |
| Plan production video | en place | Voir `00_plan_directeur.md` et `01_pipeline_execution.md`. |
| Pilote L01 | rendu_v3 | MP4 V3 audio-driven disponible avec illustrations cartoon et timing calé sur l'audio. |
| Generation audio/video | partiel | Voix de secours edge-tts corrigée, images fallback local, 5 clips Sora générés. |
| Montage pilote | fait_v3 | Rendu V3 720p/24fps disponible: `exports/debutant_D1_L01_ecosysteme_brvm_v3.mp4`. |

## Decision actuelle

On valide d'abord le pilote `debutant_D1_L01_ecosysteme_brvm` avant de produire les autres lecons.
Un rendu V3 audio-driven existe et sert maintenant de base de revue.

Raison:

- le pilote fixe la qualite commerciale;
- il evite de produire 37 videos avec un mauvais standard;
- il permet de figer la voix, le style visuel et les composants de montage.

## Prochaine session: ordre exact

1. Revoir `exports/debutant_D1_L01_ecosysteme_brvm_v3.mp4`.
2. Corriger le rythme ou les textes de cartes si necessaire.
3. Remplacer la voix edge-tts par ElevenLabs quand disponible.
4. Reexporter la version premium.
5. Passer `06_checklist_qualite.md`.
6. Si le pilote est valide, produire D1 L02 avec le meme pipeline.

## Risques principaux

| Risque | Impact | Reponse |
| --- | --- | --- |
| Voix trop robotique | Formation peu premium | Regenerer avec consigne plus orale, phrases plus courtes. |
| Images avec texte parasite | Perte de controle | Rejeter et regenerer sans texte. |
| Sora genere des labels faux | Risque qualite | Interdire texte dans Sora, labels ajoutes au montage. |
| Video trop lente | Abandon apprenant | Couper les silences, condenser les transitions. |
| Trop de jargon | Debutant perdu | Ajouter definition simple, reduire densite. |
| Trop marketing | Perte de credibilite finance | Revenir au style formation sobre. |

## Points a ne jamais oublier

- Une lecon = une idee principale.
- Audio d'abord, montage ensuite.
- Les chiffres et textes importants sont controles.
- Les exemples ne sont pas des recommandations.
- Le pilote doit etre juge comme un produit vendable.

## Definition du standard pilote valide

Le pilote est valide si on peut repondre oui a ces questions:

- La voix donne-t-elle envie de continuer ?
- Le debutant comprend-il le circuit d'un ordre ?
- Le schema reste-t-il memorisable ?
- La video est-elle lisible sur mobile ?
- Les visuels sont-ils professionnels sans etre decoratifs ?
- Le quiz confirme-t-il la comprehension ?
- La miniature peut-elle vendre la lecon ?

## Journal des decisions

| Date | Decision | Raison |
| --- | --- | --- |
| 2026-05-23 | Stack retenue: GPT-5, ElevenLabs, gpt-image-2, Sora 2, montage controle | Separation claire entre creation generative et exactitude pedagogique. |
| 2026-05-23 | Pilote choisi: Debutant D1 L01 | Lecon simple, structurante, ideale pour valider le standard. |
| 2026-05-23 | Textes critiques rendus au montage | Eviter les erreurs de texte dans les images/videos IA. |
| 2026-05-23 | Style V2 validé pour le pilote L01 | Fusion explainer pédagogique + formation BRVM locale, sans copie de personne ou contenu source. |
| 2026-05-23 | Rendu V2 animé produit | Correction du côté statique avec flèches, pictogrammes, cartes progressives et audio TTS préparé. |
| 2026-05-23 | Rendu V3 audio-driven produit | Timing calé sur les timestamps audio et pictogrammes remplacés par illustrations cartoon/personnages. |
