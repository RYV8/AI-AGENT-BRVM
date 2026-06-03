# Template lecon production - A copier

Remplacer les champs entre crochets avant production.

## Fichiers a creer

```text
manifest.md
01_script_audio_elevenlabs.md
02_storyboard.md
03_prompts_generation.md
04_plan_montage.md
05_quiz_validation.md
06_checklist_qualite.md
```

---

# manifest.md

## Identite

- Niveau: [Debutant/Intermediaire/Expert]
- Lot: [D1/I2/E3]
- Lecon: [L01]
- Titre: [Titre]
- Slug: `[slug]`
- Duree cible: [x a y minutes]
- Public: [profil apprenant]

## Objectif pedagogique

[Une phrase: ce que l'apprenant doit savoir faire apres la video.]

## Message central

[Phrase memoire de la lecon.]

## Structure finale

1. Hook.
2. Schema central.
3. Lecture guidee.
4. Exemple BRVM.
5. Erreur a eviter.
6. Mini exercice.
7. Conclusion.

## Assets a produire

- Audio: `audio/voiceover_master.wav`.
- Sous-titres: `subtitles/fr.srt`.
- Images: `images/`.
- Clips: `video_clips/`.
- Export: `exports/[slug].mp4`.
- Miniature: `exports/[slug]_thumbnail.png`.

---

# 01_script_audio_elevenlabs.md

## Parametres voix recommandes

- Langue: francais
- Ton: formateur calme, clair, professionnel
- Rythme: naturel, pose
- Duree cible: [x a y minutes]

## Prononciation a verrouiller

- BRVM: `be erre ve em`
- SGI: `esse ge i`
- DC/BR: `de ce be erre`

## Texte final a envoyer a ElevenLabs

[Script oral final, sans consignes visuelles.]

---

# 02_storyboard.md

## Beat sheet

| Beat | Duree cible | Audio | Visuel principal | Texte controle a l'ecran |
| --- | ---: | --- | --- | --- |
| 01 | 0:00-0:30 | [hook] | [visuel] | [texte] |
| 02 | 0:30-1:30 | [idee] | [schema] | [texte] |

## Scenes

### Scene 01 - [Nom]

- Objectif:
- Visuel:
- Montage:
- Texte controle:

---

# 03_prompts_generation.md

## Prompt ElevenLabs

```text
[Prompt voix]
```

## Prompts gpt-image-2

### Image 01 - [Nom]

```text
Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: [demande]
Constraints: no readable text, no logos, no numbers, no watermark.
```

## Prompts Sora 2

### Clip 01 - [Nom]

```text
Create a [x]-second educational finance clip in 16:9.
Important: no readable text, no logos, no numbers, no subtitles.
```

---

# 04_plan_montage.md

## Timeline

### [timecode] - [scene]

- Asset:
- Overlay:
- Animation:
- Audio:

## Sous-titres

- Generer apres audio final.
- Verifier sigles et noms propres.

---

# 05_quiz_validation.md

## Questions

### Question 1

[Question]

A. [Reponse]  
B. [Reponse]  
C. [Reponse]  
D. [Reponse]

Bonne reponse: [lettre].

Correction: [explication].

---

# 06_checklist_qualite.md

## Gate 1 - Pedagogie

- [ ] Une seule idee principale.
- [ ] Schema central clair.
- [ ] Exemple BRVM prudent.
- [ ] Erreur a eviter utile.
- [ ] Mini exercice present.

## Gate 2 - Production

- [ ] Audio propre.
- [ ] Visuels sans texte parasite.
- [ ] Sous-titres lisibles.
- [ ] Export 16:9.
- [ ] Miniature creee.
