# Format de production audio / video

Ce format sert a preparer les scripts pour une IA de generation.

## Regle simple

- Couche audio: uniquement le bloc `Voix off prete a enregistrer`.
- Couche video: `Visuel d'ouverture`, `Schema a l'ecran`, `Lecture guidee du schema`, `Exemple BRVM`, `Erreur a eviter`, `Conclusion`.
- Aucun marqueur de mise en scene ne doit rester dans la couche audio.

## Usage recommande

1. Generer l'audio a partir du bloc voix off.
2. Generer le storyboard video a partir du reste du bloc de lecon.
3. Garder le meme ordre pedagogique pour les deux couches.

## Objectif

Conserver la precision du message sans melanger narration et mise en scene.
