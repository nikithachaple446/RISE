# RISE — Research. Identify. Skill. Evolve.

RISE is a student-guidance web application for exploring education pathways, interests, skills, and personal goals. Guidance is tailored to 10th / SSC, Intermediate, Degree, B.Tech, or Other. Interest suggestions are exploratory and are **not** a scientifically validated career assessment.

## Features

- Account registration, login, logout, bcrypt password hashing, and JWT-protected APIs
- Editable student profile and level-specific dashboard
- Pathway, course, college, career, and official-resource guidance
- Research search and college filters; admissions facts link to official sources rather than invented cut-offs or fees
- Interest questionnaire with validated answers and saved recommendations
- Skill roadmaps, learning resources, and student-level progress tracking
- Personal goals, status management, and recommended next steps
- FastAPI OpenAPI documentation at `/docs`

## Technology Stack

- Frontend: HTML, CSS, and browser JavaScript modules
- Backend: Python, FastAPI, Pydantic, and SQLAlchemy
- Database: SQLite
- Authentication: bcrypt password hashes and signed JWT bearer tokens
- Tests: pytest and FastAPI's HTTP test client

## Project Structure

```text
RISE/
  backend/app/          FastAPI configuration, models, routers, and seed data
  database/             Default SQLite database directory
  docs/                 Architecture notes
  frontend/             HTML pages, styles, shared JS, and page modules
  tests/                Isolated API and student-journey tests
  requirements.txt       Python dependencies
  run.py                Local Uvicorn entry point
  .env.example          Safe configuration template
```

## Installation

Python 3.11 or newer is recommended. From the project root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On macOS/Linux, activate with `source venv/bin/activate` and copy the template with `cp .env.example .env`.

## Environment Configuration

The application reads configuration from environment variables and the root `.env` file. `.env` is ignored by Git; do not commit it or share its contents.

| Variable | Purpose | Default / guidance |
| --- | --- | --- |
| `APP_ENV` | Environment mode | `development`; use `production` for deployments |
| `SECRET_KEY` | JWT signing key | Development-only fallback; production requires a unique random key of at least 32 bytes with high character diversity |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime | `10080` (7 days) |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./database/rise.db` |
| `CORS_ORIGINS` | Allowed browser origins | Local app and frontend-server origins; production must specify explicit HTTPS origins and must not include localhost |

Before production, provide a securely generated `SECRET_KEY` and production-specific `CORS_ORIGINS` through the deployment environment or a protected `.env`. Never use the development fallback in production. Do not put credentials in source control or logs.

## Database Setup And Safety

The default SQLite file is `database/rise.db`. On startup, SQLAlchemy creates missing tables and the catalogue seeder inserts missing catalogue rows using natural keys. Existing rows are not deleted or overwritten. SQLite foreign-key checks are enabled for application connections.

The current stabilization changes do not alter the schema, so no migration is required. If a future change modifies tables or constraints, introduce and review a migration before deploying it. Startup does not reset or delete user data.

## Run The Application

From the project root with the virtual environment active:

```powershell
python run.py
```

Open the app at `http://127.0.0.1:8000/` and API docs at `http://127.0.0.1:8000/docs`. FastAPI serves the frontend and API from the same process. To serve the frontend separately at `http://localhost:8768`, start a second terminal and run `python -m http.server 8768 --directory frontend`; the checked-in CORS defaults permit that origin and the client calls `http://127.0.0.1:8000/api`.

## Run Tests

```powershell
python -m pytest -vv
```

The test fixture sets a unique SQLite database under the operating system's temporary directory before importing the application, then disposes and removes that database at session end. Tests do not use the project database configured in `.env`.

## API Overview

| Area | Routes |
| --- | --- |
| Auth | `/api/auth/register`, `/login`, `/logout`, `/me` |
| Profile | `/api/profile` |
| Guidance/catalogue | `/api/level/overview`, `/api/pathways`, `/courses`, `/colleges`, `/careers`, `/guides`, `/skills`, `/resources` |
| Research | `/api/research/search` |
| Identify | `/api/identify/questions`, `/submit`, `/latest` |
| Dashboard and tracking | `/api/dashboard`, `/api/progress`, `/api/goals` |

Authenticated browser pages keep the access token in `localStorage` and send it as a bearer token. For Swagger's OAuth2 Authorize flow, use `/api/auth/token` with the account email as the username.

## Known Limitations

- Tokens are stateless; logout clears the browser token but does not revoke a copied token before its expiry.
- Catalogue content is manually maintained seed data. Admission requirements, links, dates, fees, and eligibility can change; verify them with the relevant official authority.
- The recommendation questionnaire is a short interest exercise, not a psychometric or aptitude test.

## Further Reading

See [docs/architecture.md](docs/architecture.md) for a concise architecture diagram.
