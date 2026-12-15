$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$dir = if (Test-Path .venv312) { ".venv312" } else { ".venv" }
if (!(Test-Path $dir\Scripts\python.exe)) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE) { throw "Install Python 3.12 with the Python launcher." }
}
$python = "$dir\Scripts\python.exe"
& $python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE) { throw "Dependency installation failed." }
npm.cmd ci
if ($LASTEXITCODE) { throw "Install Node.js 22 and check npm connectivity." }
npm.cmd run build
if ($LASTEXITCODE) { throw "Frontend build failed." }
& $python manage.py runserver 127.0.0.1:8000 --noreload
