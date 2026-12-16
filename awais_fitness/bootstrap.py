"""Local development setup. Run with Python 3.12 from a checkout."""

import os
import secrets
import shutil
import subprocess
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / (".venv312" if (ROOT / ".venv312").exists() else ".venv")
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def configure():
    target = ROOT / ".env"
    if target.exists():
        print("Keeping existing .env")
        return
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    if template.splitlines().count("SECRET_KEY=") != 1:
        raise SystemExit("Expected one blank SECRET_KEY in .env.example")
    content = template.replace("SECRET_KEY=", "SECRET_KEY=" + secrets.token_urlsafe(64))
    with open(
        target,
        "x",
        encoding="utf-8",
        opener=lambda path, flags: os.open(path, flags, 0o600),
    ) as f:
        f.write(content)
    print("Created a private .env with a new Django key.")


def main():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("Install Node.js 22 or 24 with npm and reopen the terminal.")
    if not PYTHON.exists():
        venv.create(VENV, with_pip=True)
    run(PYTHON, "-m", "pip", "install", "-r", "requirements-dev.txt")
    run(PYTHON, "-m", "pip", "check")
    run(npm, "ci", "--no-audit", "--no-fund")
    run(npm, "run", "build")
    configure()
    run(PYTHON, "manage.py", "check")
    run(PYTHON, "manage.py", "collectstatic", "--noinput")
    run(PYTHON, "manage.py", "test", "--settings=config.test")
    print("Setup complete. MongoDB connectivity has not been tested.")


if __name__ == "__main__":
    main()
