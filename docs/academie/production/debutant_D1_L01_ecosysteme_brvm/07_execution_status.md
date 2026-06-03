# Statut d'exécution - Débutant D1 L01

Dernière mise à jour: 2026-05-23

## Rendus disponibles

Trois rendus existent maintenant:

- V1 prototype: `exports/debutant_D1_L01_ecosysteme_brvm.mp4`
- V2 animée: `exports/debutant_D1_L01_ecosysteme_brvm_v2.mp4`
- V3 recommandée: `exports/debutant_D1_L01_ecosysteme_brvm_v3.mp4`

## V3 recommandée

- Résolution: 1280x720
- Fréquence: 24 fps
- Durée: 7 min 16 s
- Vidéo: H.264, yuv420p
- Audio: AAC mono, voix française de secours via `edge-tts`
- Timeline: calée sur les timestamps réels de `subtitles/fr_edge.vtt`
- Style: explainer audio-driven avec illustrations cartoon/personnages, bureau SGI, bâtiment BRVM et registre DC/BR
- Sous-titres V3: `subtitles/fr_v3.srt`
- Miniature V3: `exports/debutant_D1_L01_ecosysteme_brvm_thumbnail_v3.png`
- Captures QC V3: `exports/v3_qc_frames/contact_sheet.jpg`
- Résumé de rendu: `exports/render_summary_v3.json`

## Corrections V3 appliquées

- La durée des scènes n'est plus répartie proportionnellement: chaque section suit l'audio réel.
- Les apparitions sont plus rapides et plus fréquentes.
- Les pictogrammes simples de la V2 ont été remplacés par des illustrations cartoon rendues au montage:
  - investisseur avec tablette;
  - SGI avec deux personnes, bureau et ordinateur;
  - BRVM avec bâtiment institutionnel et tableau de marché;
  - DC/BR avec registre, base de conservation et validation;
  - erreur à éviter avec comparaison visuelle;
  - exercice avec cartes qui se remettent en ordre.
- Le jeton d'ordre circule dans les scènes de circuit et d'exemple.
- La barre de progression suit l'avancée réelle de la leçon.

## Corrections déjà conservées

- Ajout de la charte d'animation fusionnée: `../05_charte_animation_explainer.md`
- Storyboard V2/V3 enrichi: apparition progressive, flèches dessinées, acteur visuel pour investisseur, SGI, BRVM et DC/BR.
- Script audio renforcé avec les noms complets:
  - BRVM: Bourse Régionale des Valeurs Mobilières
  - DC/BR: Dépositaire Central et Banque de Règlement
- Texte envoyé au TTS préparé pour la prononciation:
  - `BRVM` devient `B R V M`
  - `SGI` devient `S G I`
  - `DC/BR` devient `D C B R`
  - corrections d'accents: `marché`, `structuré`, `post-marché`, etc.

## Assets produits

- `audio/voiceover_master.mp3`
- `audio/voiceover_tts_input.txt`
- `exports/debutant_D1_L01_ecosysteme_brvm_v3.mp4`
- `exports/debutant_D1_L01_ecosysteme_brvm_silent_v3.mp4`
- `exports/debutant_D1_L01_ecosysteme_brvm_thumbnail_v3.png`
- `exports/v3_audio_driven_segments/`
- `exports/v3_qc_frames/contact_sheet.jpg`
- `exports/render_summary_v3.json`
- `subtitles/fr_v3.srt`

## Décisions prises pendant l'exécution

- Les références YouTube validées servent uniquement d'inspiration de style, sans copie de personne, voix, contenu ou mise en scène reconnaissable.
- Les textes, schémas, labels, flèches et quiz restent rendus au montage, pas dans les images ou vidéos génératives.
- L'API image compatible a retourné `404` sur `/images/generations`; les personnages V3 sont donc des illustrations dessinées par code, pas encore des images `gpt-image-2`.
- L'API `afri-voice-design` a retourné des erreurs `500`; la voix actuelle reste une voix de secours `edge-tts`.

## Qualité actuelle

La V3 est le rendu recommandé pour validation pédagogique. Elle corrige les deux remarques principales:

- animations trop lentes: scènes calées sur l'audio et apparitions plus rapides;
- icônes peu attractives: remplacement par des illustrations cartoon et scènes plus concrètes.

Elle n'est pas encore la version premium finale tant que les points suivants ne sont pas remplacés:

- voix ElevenLabs définitive;
- personnages/images générés par `gpt-image-2` quand l'endpoint sera disponible;
- éventuellement quelques micro-effets sonores très discrets pour les cartes et validations.

## Prochaine étape logique

1. Revoir `exports/debutant_D1_L01_ecosysteme_brvm_v3.mp4`.
2. Valider le nouveau niveau d'animation et le style cartoon.
3. Si validée, promouvoir la V3 comme master de la leçon 1.
4. Appliquer le même standard à `D1 L02 - Lire une cotation`.
