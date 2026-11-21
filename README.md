# RISE — Research. Identify. Skill. Evolve.

RISE is a student guidance platform. It helps students research educational options, identify interests, build skills and plan next steps according to their current level: 10th / SSC, Intermediate, Degree, B.Tech, or Other.

This repository is a working full-stack application (HTML/CSS/JavaScript frontend, FastAPI backend, SQLite database), not a static landing-page prototype.

## Problem statement

Students often choose streams, colleges and careers from rumours, coaching advertisements or incomplete WhatsApp lists. Cut-offs, fees and “management seats” are frequently misstated. RISE gives a structured place to:

- See options that match the student’s current educational level
- Read process guidance with links to official portals
- Explore courses, colleges and careers without invented rankings or fees
- Track skills and personal goals

Interest suggestions are labelled clearly: they are **not** a scientifically validated career assessment.

## Features

- Registration, login, logout and bcrypt password hashing
- JWT-protected student dashboard and profile (editable)
- Level-specific guidance (streams after 10th; Intermediate counselling and colleges; degree and B.Tech career/skill tracks)
- Research search and filters (no hostel filter)
- Identify questionnaire with saved recommendations
- Skill roadmaps, free learning resources and progress tracking
- Evolve goals and recommended next steps
- OpenAPI docs at `/docs`

## Technologies

- Frontend: HTML, CSS, JavaScript
- Backend: Python, FastAPI, Pydantic, SQLAlchemy
- Database: SQLite
- Auth: bcrypt + JWT

## Architecture

The FastAPI process serves both `/api/*` and the static frontend. Authenticated pages store a JWT in `localStorage` and send it as a `Bearer` token.

See `docs/architecture.md` for a short diagram.

## Folder structure

```
RISE/
  frontend/          # Pages, styles, JS modules
  backend/app/       # FastAPI app, models, routers, seed data
  database/          # SQLite file created on first run
  docs/              # Extra notes
  requirements.txt
  run.py
  .env.example
```

## Setup

1. Install Python 3.11+ (3.12 also works).
2. From the project root:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

On macOS/Linux use `source venv/bin/activate` and `cp .env.example .env`.

3. Set a long random `SECRET_KEY` in `.env` before any shared deployment.

## How to run

From the project root, with the virtual environment active:

```bash
python run.py
```

Then open:

- App: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs

The same server hosts the frontend, so you do not need a separate static server. If you do open HTML via another port (for example Live Server on 5500), the frontend will call `http://127.0.0.1:8000/api`.

## API documentation

Interactive Swagger UI is at `/docs`. Main groups:

| Area | Prefix |
| --- | --- |
| Auth | `/api/auth` |
| Profile | `/api/profile` |
| Catalogue (pathways, courses, colleges, skills, resources, guides) | `/api/...` |
| Research search | `/api/research/search` |
| Identify | `/api/identify` |
| Dashboard, progress, goals | `/api/dashboard`, `/api/progress`, `/api/goals` |

Register and login return `{ "access_token", "token_type": "bearer" }`. For Swagger “Authorize”, use `/api/auth/token` with **username = email**.

## Database

SQLite path (default): `database/rise.db`.

Tables include users, profiles, pathways, courses, colleges, careers, skills, resources, guides, skill progress, goals and identify sessions.

Catalogue rows are inserted automatically the first time the app starts. User data persists across restarts.

## Screenshots

Add screenshots here after running locally (landing page, dashboard, Intermediate college guidance, Identify results).

Suggested files: `docs/screenshots/landing.png`, `docs/screenshots/dashboard.png`.

## Security notes

- Never commit `.env`
- Passwords are hashed; they are not stored or returned in plaintext
- College cut-offs and fees are not fabricated; official URLs are provided instead

## Licence

Educational project. Official portals (TG EAPCET, JoSAA, NTA, universities) remain the source of truth for admissions.
