# Production video de l'academie BRVM

Ce dossier contient les lots prets pour la production audio, image, video et montage.

## Documents de pilotage

- `00_plan_directeur.md`: mission, stack IA, standard pedagogique et definition de qualite.
- `01_pipeline_execution.md`: pipeline executable pour produire une lecon de bout en bout.
- `02_roadmap_lots.md`: ordre de production des 37 lecons par lots.
- `03_cockpit_suivi.md`: point de reprise rapide et decisions courantes.
- `04_checklists_operationnelles.md`: checklists avant, pendant et apres production.
- `templates/template_lecon_production.md`: modele a copier pour une nouvelle lecon.
- `templates/template_lot_production.md`: modele a copier pour un lot complet.

## Methode retenue

Chaque lecon passe par un dossier autonome avec:

1. un manifeste de production;
2. un script oral final pour ElevenLabs;
3. un storyboard minute par minute;
4. les prompts pour images et clips video courts;
5. un plan de montage controle;
6. une checklist qualite avant publication.

## Regle de qualite

Les modeles generatifs servent a produire la voix, les images d'appui et les clips courts.
Les elements exacts restent controles au montage: textes a l'ecran, schemas, fleches,
sous-titres, tableaux, definitions et rappels pedagogiques.

## Pilote

Le premier pilote est:

- `debutant_D1_L01_ecosysteme_brvm`

Il sert de reference pour le rythme, le niveau de finition et la charte des videos suivantes.

## Prochaine action

Produire le pilote dans cet ordre:

1. Generer l'audio ElevenLabs depuis `debutant_D1_L01_ecosysteme_brvm/01_script_audio_elevenlabs.md`.
2. Generer les images et clips depuis `debutant_D1_L01_ecosysteme_brvm/03_prompts_generation.md`.
3. Monter la video avec `debutant_D1_L01_ecosysteme_brvm/04_plan_montage.md`.
4. Valider avec `debutant_D1_L01_ecosysteme_brvm/06_checklist_qualite.md`.
5. Corriger le pilote avant de produire D1 L02 a L05.
