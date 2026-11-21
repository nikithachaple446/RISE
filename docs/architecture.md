# RISE architecture

RISE is a small modular web application:

- The browser loads static HTML, CSS and JavaScript from `frontend/`.
- The FastAPI app in `backend/app` exposes JSON APIs under `/api` and serves the frontend.
- SQLite stores users, profiles, catalogue content, goals and progress.

```
Browser  →  FastAPI (REST + static files)  →  SQLAlchemy  →  SQLite
```

Authentication uses a JWT access token stored in the browser after login or registration. Passwords are hashed with bcrypt and are never returned by the API.

Level-specific guidance is filtered by the `education_level` field on the user (`ssc`, `intermediate`, `degree`, `btech`, `other`). Catalogue tables (pathways, courses, colleges, skills, resources, guides) are seeded at first startup.
