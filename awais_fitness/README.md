# Awais Fitness

Django web edition. The Tkinter and MySQL prototype remains at repository root. This app starts with an empty MongoDB database. It does not import desktop credentials or health records.

## Start in Codex on Windows

Install Python 3.12 with the Python launcher and Node.js 22 or 24 with npm. From the repository root on the Django branch, run in PowerShell

```powershell
cd awais_fitness
py -3.12 bootstrap.py
```

The setup creates .venv, installs pinned development and runtime dependencies, rebuilds frontend assets from package-lock.json, checks Python dependencies and runs the Django tests in memory. It creates a local .env from .env.example with a unique key only when .env is absent. Keep .env private. If you created it manually, ensure SECRET_KEY is populated. Run the setup again after dependency changes. In Codex or VS Code select `.venv\Scripts\python.exe` as the interpreter.

On Linux or macOS use `python3.12 bootstrap.py` and substitute `.venv/bin/python` for the Windows interpreter below.

## Preview without MongoDB

```powershell
.\.venv\Scripts\python.exe manage.py runserver --settings=config.demo --noreload
```

Open http://127.0.0.1:8000/signup/ and use fictional data. Stop with Ctrl+C to clear all preview data. Nothing transfers to MongoDB. The standalone preview.ps1 also installs dependencies and starts the preview without creating .env.

## Connect MongoDB later

Run the following on the computer hosting MongoDB Community Server. A remote Codex workspace has its own localhost. The default URI is `mongodb://localhost:27017/` and the database is `awais_fitness`. Edit MONGODB_URI and MONGODB_NAME in your local .env if needed. Start MongoDB and stop the preview before running these commands.

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from mongoengine.connection import get_db; print(get_db().command('ping'))"
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/signup/ and create an account. Save a profile, log a workout and revisit the overview. MongoEngine creates collections on first use. No SQL migrations are required. Rebuild frontend assets after editing templates or CSS.

## Tests

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test
```

Tests use a disposable in-memory database. Never run a public server with test settings.

## Implementation and roadmap

1. Core web app. MongoEngine stores users, profiles, snapshots, private exercises, sessions and daily checklists. Django authenticates a transient user object with a MongoDB backend and signed cookies. Session identity determines ownership. New accounts have the client role. Coach access is reserved for future development.
2. Tracking. Six training days plus recovery. Repeat an exercise row to change loads between sets. The first load establishes a baseline. A higher load earns a PR. Weeks start Monday in Pakistan time and an unfinished current week allows the previous streak to stand.
3. Targets. Adult Mifflin-St Jeor estimates use activity factors from 1.2 to 1.9. Maintenance uses TDEE, bulk adds 10%, cut subtracts 10%. Meal examples allocate energy and macro budgets. Completion credits the budget, without measuring actual food intake. POST /api/me/preview/ accepts profile fields and returns estimates without saving.
4. Local acceptance. Verify MongoDB persistence after a restart, unique indexes, separate accounts, daily rollover and concurrent saves. Before public deployment add login throttling, recovery, revocable sessions, history pagination, backup and deletion workflows, and review nutrition assumptions. Configure HTTPS, DEBUG=False, a private key, explicit allowed hosts and collectstatic. Review manage.py check --deploy.
5. AI coach. GET /api/me/context/ returns the current account's targets and rolling seven days of exercises without email, password or notes. No model receives user data. Add opt-in consent, retention controls and chat history before connecting an AI provider.
