$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE) { throw "Install Python 3.12 with the Python launcher." }
}
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt mongomock==4.3.0
if ($LASTEXITCODE) { throw "Dependency installation failed." }
npm.cmd ci
if ($LASTEXITCODE) { throw "Install Node.js 22 and check npm connectivity." }
npm.cmd run build
if ($LASTEXITCODE) { throw "Frontend build failed." }
& $python manage.py runserver 127.0.0.1:8000 --settings=config.demo --noreload
