# Awais Fitness

Django web edition. The Tkinter and MySQL prototype remains at repository root. This app starts with an empty MongoDB database. It does not import desktop credentials or health records.

## Try the app without MongoDB

Install Python 3.12 with the Windows launcher and Node.js 22. In PowerShell from the repository root on feature/django-fitness run

```powershell
cd awais_fitness
.\preview.ps1
```

Open http://127.0.0.1:8000/signup/ and create a fictional account for testing. The script installs dependencies, builds the assets and starts a local server. No .env file is required. The preview uses mongomock in memory. Stop it with Ctrl+C to erase all preview accounts and logs. Preview data never transfers to MongoDB.

If you prefer manual setup, create the virtual environment and build assets as below, skip .env creation, install mongomock==4.3.0 in the virtual environment and run `python manage.py runserver --settings=config.demo --noreload` using that environment.

Try changing your password in Profile, adding two measurements and removing the latest. Log a workout, edit the duration and check the weekly activity totals. Deleting a session recalculates volume and personal records. The signed-in progress summary is available at GET /api/me/progress/.

## Windows setup with persistent MongoDB

Install Python 3.12, Node.js 22 and MongoDB Community Server. Run these commands from the repository root in PowerShell.

```powershell
cd awais_fitness
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
npm.cmd run build
if (!(Test-Path .env)) {
    $key = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
    (Get-Content .env.example) -replace '^SECRET_KEY=$', "SECRET_KEY=$key" | Set-Content -Encoding ascii .env
}
```

For local MongoDB the defaults use localhost port 27017 and database awais_fitness. With authentication, set MONGODB_URI privately in .env and set MONGODB_NAME to the matching database. Keep .env out of version control. Ensure the server is running. Compass alone is a client.

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from mongoengine.connection import get_db; print(get_db().command('ping'))"
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/signup/ and create an account. Save a profile, log a workout and revisit the overview. MongoEngine creates collections on first use. No SQL migrations are required. Rebuild frontend assets after editing templates or CSS.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install mongomock==4.3.0
.\.venv\Scripts\python.exe manage.py test --settings=config.test
```

Tests use a disposable in-memory database. Never run a public server with test settings.

## Implementation and roadmap

1. Core web app. MongoEngine stores users, profiles, snapshots, private exercises, sessions and daily checklists. Django authenticates a transient user object with a MongoDB backend and signed cookies. Session identity determines ownership. New accounts have the client role. Coach access is reserved for future development.
2. Tracking. Six training days plus recovery. Repeat an exercise row to change loads between sets. The first load establishes a baseline. A higher load earns a PR. Weeks start Monday in Pakistan time and an unfinished current week allows the previous streak to stand.
3. Targets. Adult Mifflin-St Jeor estimates use activity factors from 1.2 to 1.9. Maintenance uses TDEE, bulk adds 10%, cut subtracts 10%. Meal examples allocate energy and macro budgets. Completion credits the budget, without measuring actual food intake. POST /api/me/preview/ accepts profile fields and returns estimates without saving.
4. Local acceptance. Verify MongoDB persistence after a restart, unique indexes, separate accounts, daily rollover and concurrent saves. Before public deployment add login throttling, recovery, revocable sessions, history pagination, backup and deletion workflows, and review nutrition assumptions. Configure HTTPS, DEBUG=False, a private key, explicit allowed hosts and collectstatic. Review manage.py check --deploy.
5. AI coach. GET /api/me/context/ returns the current account's targets and rolling seven days of exercises without email, password or notes. No model receives user data. Add opt-in consent, retention controls and chat history before connecting an AI provider.
