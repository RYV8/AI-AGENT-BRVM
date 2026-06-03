# Prompts de generation - Debutant D1 L01 - L'ecosysteme BRVM

## Principe general

Les textes importants ne doivent pas etre generes dans les images ou clips.
Ils seront ajoutes au montage: titres, roles, schema, fleches, sous-titres et avertissements.


## References stylistiques V2

- Inspiration explainer pedagogique: https://www.youtube.com/watch?v=YlawIGJXfmo
- Inspiration formation BRVM locale: https://www.youtube.com/watch?v=FK_tYRJXN5I

Utiliser uniquement des codes generaux: rythme didactique, pictogrammes simples, fleches animees, schema qui se construit progressivement, ton professionnel. Ne copier ni personne, ni voix, ni phrases, ni mise en scene reconnaissable.

## Exigences d'animation V2

- Montrer explicitement une personne pour l'investisseur.
- Montrer un bureau/conseiller pour la SGI.
- Montrer un batiment institutionnel stylise pour la BRVM.
- Montrer un registre/coffre numerique sobre pour le DC/BR.
- Les fleches, libelles, sigles, chiffres et schemas restent rendus par code au montage.
- Les clips Sora doivent rester sans texte lisible et assez simples pour recevoir des overlays.

## Prompt ElevenLabs

### Voice design

```text
Voix francaise de formateur professionnel pour une formation financiere grand public en Afrique francophone.
Ton clair, calme, humain, rassurant et pedagogique.
Rythme pose, avec des pauses naturelles apres les idees importantes.
Articulation nette des sigles: BRVM, SGI, DC/BR, UEMOA.
Energie moyenne, pas publicitaire, pas dramatique, pas monotone.
La voix doit donner l'impression d'un formateur qui accompagne un debutant pas a pas.
```

### Parametres de sortie

- Format recommande: WAV 48 kHz si disponible, sinon MP3 haute qualite.
- Stabilite: moyenne-haute.
- Similarite/style: constant pour toute l'academie.
- Normalisation ensuite: -16 LUFS pour video web.

## Prompts gpt-image-2

### Image 01 - Hook investisseur

```text
Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a polished educational finance scene for a BRVM beginner course.
Scene/backdrop: modern West African urban office, soft daylight, calm professional atmosphere, subtle abstract financial display in the background with no readable numbers or letters.
Subject: an adult African investor looking thoughtfully at a tablet or laptop, preparing to understand how a stock order works.
Composition: leave clean empty space in the center-left for title text added later, subject on the right third, balanced and uncluttered.
Style: premium online course visual, realistic but slightly editorial, warm neutral colors, restrained green and gold accents.
Constraints: no readable text, no logos, no stock tickers, no real company names, no watermark, no distorted hands, no exaggerated trading floor.
```

### Image 02 - SGI intermediaire

```text
Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a professional scene illustrating a financial intermediary receiving and transmitting a stock order.
Scene/backdrop: clean advisory desk in a West African financial services office, document folder, tablet, subtle interface shapes without readable text.
Subject: two professionals discussing an investment order in a calm, trustworthy setting.
Composition: leave empty space on the left for labels and arrows added in editing, desk and people on the right.
Style: realistic premium training visual, clear lighting, sober colors with green accent.
Constraints: no readable text, no logos, no bank names, no paper with legible content, no dramatic trading gestures, no watermark.
```

### Image 03 - Marche organise BRVM abstrait

```text
Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create an abstract organized stock market visual for an educational BRVM course.
Scene/backdrop: clean modern financial market environment, abstract order flow, subtle boards and panels, no real exchange branding.
Subject: visual metaphor for buyers and sellers meeting through an organized market.
Composition: central perspective with clean negative space for a rendered diagram overlay.
Style: premium, sober, institutional, African market context through subtle warm light and refined colors.
Constraints: no readable text, no numbers, no logos, no real company names, no chaotic trading floor, no watermark.
```

### Image 04 - Reglement livraison et conservation

```text
Use case: scientific-educational
Asset type: 16:9 course video background, no text
Primary request: Create a clean visual metaphor for post-trade settlement and custody of securities.
Scene/backdrop: secure digital records environment, abstract documents, verified transaction flow, subtle vault-like design without being cartoonish.
Subject: final validation and safekeeping of a financial security after a stock trade.
Composition: central calm composition, generous space for overlay labels.
Style: premium fintech education, sober, trustworthy, dark gray with gold and blue accents.
Constraints: no readable text, no locks as cartoon icons, no logos, no numbers, no watermark.
```

### Image 05 - Miniature video

```text
Use case: scientific-educational
Asset type: YouTube and course platform thumbnail, 16:9, no text
Primary request: Create a premium thumbnail background for a beginner BRVM course lesson about the path of a stock order.
Scene/backdrop: clean educational finance composition with four abstract connected blocks flowing left to right, modern West African finance mood.
Subject: confident beginner investor and a simple visual path suggesting an order moving through a market system.
Composition: leave strong empty space on the left and center for large title text added later, main subject on the right, clear depth.
Style: polished, market-ready, realistic editorial with subtle infographic feel, green, gold, blue and neutral tones.
Constraints: no readable text, no logos, no tickers, no company names, no watermark.
```

## Prompts Sora 2

### Clip 01 - Introduction du circuit

```text
Create an 8-second cinematic but sober educational finance clip in 16:9.
Scene: a beginner investor in a modern West African office looks at a tablet, then abstract light lines move from the tablet toward a clean market interface. Keep the person visible enough to identify the investor role.
Mood: calm, professional, premium online course.
Camera: slow push-in, stable, no handheld shake.
Important: no readable text, no logos, no numbers, no company names, no subtitles. Leave space for title overlays added later.
```

### Clip 02 - Transmission SGI

```text
Create an 8-second educational finance clip in 16:9.
Scene: a financial intermediary receives a digital order on a tablet in a sober advisory office, and a subtle animated line moves forward, representing transmission to an organized market.
Mood: professional, clear, trustworthy, not dramatic.
Camera: smooth lateral movement from desk to abstract interface.
Important: no readable text, no logos, no numbers, no brand names, no subtitles. Interface details must be abstract.
```

### Clip 03 - Marche organise

```text
Create an 8-second abstract educational stock market clip in 16:9.
Scene: an institutional market building or abstract exchange hall, with buyer and seller flows represented by clean moving lines converging into a structured market grid, then leaving as matched transactions.
Mood: sober, institutional, premium training.
Camera: slow orbital movement around the abstract grid.
Important: no readable text, no numbers, no logos, no real exchange names, no subtitles. Keep the visual simple enough for diagram overlays.
```

### Clip 04 - Finalisation post-marche

```text
Create an 8-second premium fintech education clip in 16:9.
Scene: an abstract transaction line reaches a secure digital register for settlement and custody, then a clean verification pulse confirms finalization.
Mood: calm, secure, professional.
Camera: slow forward movement, minimal animation.
Important: no readable text, no numbers, no logos, no company names, no subtitles. Avoid cartoon locks and exaggerated cybersecurity visuals.
```

### Clip 05 - Conclusion schema

```text
Create an 8-second clean abstract closing clip for an online finance course in 16:9.
Scene: four empty connected blocks appear as a calm pathway, with light flowing from left to right, on a refined neutral background.
Mood: clear, memorable, premium education.
Camera: static or very slow push-in.
Important: no readable text inside the blocks, no logos, no numbers, no subtitles. The actual labels will be added later in editing.
```

## Prompts de relance si resultat insuffisant

### Trop publicitaire

```text
Make the scene quieter and more educational. Remove advertising energy, dramatic lighting and sales-like composition. Keep it sober, trustworthy and suitable for a finance course.
```

### Trop charge

```text
Simplify the composition. Reduce objects, reduce visual noise, keep clear negative space for text and diagrams added later.
```

### Texte parasite

```text
Regenerate without any readable text, letters, numbers, labels, logos, tickers or subtitles. All text will be added later in editing.
```

### Pas assez africain sans stereotype

```text
Add subtle West African professional context through architecture, light, skin tones and business environment, without stereotypes, flags, traditional costumes or decorative clichés.
```
