# Securite operationnelle

## Secret scanning

- Workflow: `.github/workflows/secret-scan.yml`
- Config: `.gitleaks.toml`

## Regles de non-commit

- Ne jamais committer de `.env` avec valeurs reelles.
- Utiliser uniquement des templates `*.example` pour la documentation.
- Ne jamais committer de cles API, DSN complets, tokens ou cookies.

## Rotation des cles

- Frequence cible: trimestrielle minimum ou immediate apres incident.
- Cles a couvrir:
  - `OPENAI_COMPAT_API_KEY`
  - `ANTHROPIC_API_KEY`
  - `GOOGLE_API_KEY`
  - `ADMIN_API_SECRET`

Procedure:

1. Generer nouvelle cle dans le fournisseur.
2. Mettre a jour secret manager / CI / runtime.
3. Redemarrer services.
4. Verifier endpoint `/health` + analyse de smoke.
5. Revoquer ancienne cle.

## Hygiene logs

- Interdire l'impression de secrets dans logs applicatifs.
- Masquer tokens et credentials dans traces d'erreur.
