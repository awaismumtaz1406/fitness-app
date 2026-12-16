# Awais Fitness

Django 5.2, MongoEngine, DRF, Tailwind, Alpine and Chart.js. The web edition uses MongoDB exclusively. No SQL migrations or imports from the earlier desktop prototype are required.

## Windows

Start MongoDB Community Server locally. Install Python 3.12 and Node 22 or 24. From the repository root on a fresh checkout run

```powershell
Set-Location awais_fitness
py -3.12 bootstrap.py
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

This development machine already had a Python 3.11 environment. The separate 3.12 environment takes precedence in bootstrap and preview.ps1. From awais_fitness use

```powershell
.\.venv312\Scripts\python.exe bootstrap.py
.\.venv312\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Visit http://127.0.0.1:8000/ and create an account. Complete Profile before recording additional measurements. Repeat an exercise row for sets at different loads. Meal suggestions are budgets. Use Log a meal to count food.

Bootstrap creates a private .env only if absent. Set a random SECRET_KEY of at least 50 characters in a manually created file. Preserve its value across restarts. See .env.example for local defaults. Use a server-only MONGODB_URI without a database path, and MONGODB_NAME=awais_fitness. The health endpoint returns 503 if ping fails. No account features switch to temporary storage.

## Optional services

By default development reset links go to the local console. Keep that terminal private. Production uses SMTP. Configure EMAIL_BACKEND, EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD and DEFAULT_FROM_EMAIL. Reset links expire in 30 minutes. Verify delivery and allowed hosts before releasing.

AI Coach needs GEMINI_API_KEY and an explicitly chosen, available GEMINI_MODEL. The requested gemini-2.5-flash alias is blocked because [Google documents automatic rerouting and replacement pricing](https://ai.google.dev/gemini-api/docs/deprecations). Review current pricing and data processing terms before selecting a model. The app never chooses another model for you. A user must consent for each request. The question and summary go to Google, including recent movement names. Avoid identifiers in free text. Clearing the page removes local chat bubbles. The app stores no conversation history and cannot erase provider logs.

## Checks

```powershell
$python = ".\.venv312\Scripts\python.exe"
npm.cmd ci
npm.cmd run build
& $python -m pip check
& $python manage.py check
& $python -m ruff check .
& $python -m coverage run --source=apps manage.py test --settings=config.test
& $python -m coverage report -m
& $python verify_browser.py
```

Use .venv on fresh checkouts. Only config.test uses mongomock. Never serve test settings. Browser verification requires Chrome, MongoDB on loopback and a free port 8000. It creates and drops its own randomly named database and saves local screenshots in evidence/. Rerun the frontend build after changing templates, app.js or style.css.

## Containers and operations

From this directory with .env populated for development run `docker compose up --build`. The web listener binds to loopback. Compose uses a separate MongoDB volume and publishes no database port. The compose configuration is for local development. See [architecture and operations](docs/ARCHITECTURE.md), [API](docs/API.md), [tests](docs/TEST_REPORT.md), [traceability](docs/SRS_TRACEABILITY.md) and [progress](PROGRESS.md).
