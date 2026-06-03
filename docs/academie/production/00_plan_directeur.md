# Plan directeur - Production video Academie BRVM

## Mission principale

Produire une formation BRVM vendable et pedagogiquement solide, avec videos, voix off,
supports PDF, quiz, exercices et progression dans l'application.

Le livrable final n'est pas seulement une suite de videos. C'est un parcours complet:

- contenus video structures;
- supports de cours telechargeables;
- quiz de validation;
- cas pratiques;
- miniatures et assets marketing;
- progression integree dans l'application.

## Principe de production

On ne produit pas toute la formation d'un coup.

On suit cet ordre:

1. Pilote premium: `debutant_D1_L01_ecosysteme_brvm`.
2. Validation du standard: voix, rythme, visuels, montage, quiz, miniature.
3. Industrialisation du lot D1: lecons 1 a 5.
4. Production D2: lecons 6 a 10.
5. Production intermediaire: lots I1, I2, I3.
6. Production expert: lots E1, E2, E3, E4.

## Stack retenue

| Besoin | Outil | Role |
| --- | --- | --- |
| Raisonnement et orchestration | GPT-5 | Scripts, storyboard, prompts, controle qualite |
| Voix off | ElevenLabs | Voix principale de la formation |
| Images fixes | gpt-image-2 | Backgrounds, miniatures, visuels pedagogiques |
| Clips generatifs courts | Sora 2 | Plans courts, transitions, scenes abstraites |
| Montage controle | Remotion ou FFmpeg | Textes, schemas, sous-titres, export final |

## Regle centrale

Les modeles generatifs produisent des assets. Le montage final garde le controle.

Donc:

- les textes critiques sont rendus au montage;
- les schemas sont rendus au montage;
- les sous-titres sont controles au montage;
- les chiffres et exemples financiers ne sont pas laisses aux images ou videos IA;
- les noms d'entreprises ne servent qu'a l'exemple pedagogique, jamais a une recommandation.

## Standard pedagogique par lecon

Chaque video doit suivre ce squelette:

1. Hook: poser une question concrete.
2. Probleme investisseur: pourquoi cela compte.
3. Schema central: une seule idee visuelle.
4. Lecture guidee: expliquer chaque bloc.
5. Exemple BRVM: appliquer a une situation simple.
6. Erreur a eviter: corriger le mauvais reflexe.
7. Mini exercice: rendre l'apprenant actif.
8. Conclusion: phrase memoire.
9. Transition: annoncer la prochaine lecon.

## Definition d'une lecon prete a produire

Une lecon est prete pour generation audio/image/video quand elle possede:

- `manifest.md`;
- `01_script_audio_elevenlabs.md`;
- `02_storyboard.md`;
- `03_prompts_generation.md`;
- `04_plan_montage.md`;
- `05_quiz_validation.md`;
- `06_checklist_qualite.md`.

## Definition d'une lecon prete a publier

Une lecon est prete a publier quand elle possede:

- video finale 16:9;
- version courte verticale si utile;
- voix normalisee;
- sous-titres verifies;
- miniature lisible;
- support PDF ou support Markdown associe;
- quiz de validation;
- checklist qualite cochee.

## Decision de qualite

Si le pilote n'est pas vendable, on ne lance pas les autres videos.

Le pilote doit valider:

- la voix principale;
- le style visuel;
- le rythme de montage;
- la lisibilite mobile;
- la densite pedagogique;
- la methode d'export.

Une fois le pilote valide, on garde le meme standard pour tous les lots.
