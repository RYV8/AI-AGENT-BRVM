# BRVM Insight Architecture

Ce dossier documente l'etat actuel du projet.
launch backend : python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
launch frontend: npm run dev
## Fichiers
- [Backend](./backend.md)  
- [Base de donnees](./database.md)
- [Frontend](./frontend.md) npm r
- [Schema UML](./uml.md)

## Vue d'ensemble

```mermaid
flowchart LR
    U[Utilisateur] --> FE[Frontend Next.js]
    FE -->|HTTP JSON / cookies| API[Backend FastAPI]
    API --> DB[(PostgreSQL ou Supabase)]
    API --> RAW[(storage/raw)]
    API --> ANA[(storage/analytics)]
    API --> LLM[LLM providers]
    JOBS[Background jobs / scheduler] --> API
    JOBS --> DB
    JOBS --> RAW
```

## Lecture conseillee

1. Lire d'abord `backend.md` pour comprendre les services.
2. Lire `database.md` pour voir les tables et leurs liens.
3. Lire `frontend.md` pour comprendre les pages et le flux utilisateur.
4. Lire `uml.md` pour le schema global et les relations principales.
