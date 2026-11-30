# setup.ps1 - one-time setup for lora-mesh-monitor on Windows.
# Installs Python 3.12 for the current user if it is missing (via winget),
# creates a local virtual environment in .venv, installs the project and runs the tests.
# Everything except Python itself stays inside this folder; other projects are not touched.
#
# Run:  cd C:\myprojects\lora-mesh-monitor ; .\setup.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Find-Python {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:ProgramFiles\Python312\python.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $p = & py -3 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { return $p.Trim() }
    }
    return $null
}

function Check($what) {
    if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)" }
}

Write-Host "== 1/4 Looking for Python ==" -ForegroundColor Cyan
$python = Find-Python
if (-not $python) {
    Write-Host "Python not found, installing Python 3.12 for the current user..." -ForegroundColor Yellow
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $python = Find-Python
    if (-not $python) { throw "Python is still not found after install. Install it from python.org and run this script again." }
}
& $python --version
Check "python --version"

Write-Host "== 2/4 Creating virtual environment .venv ==" -ForegroundColor Cyan
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $python -m venv .venv
    Check "venv"
}
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "== 3/4 Installing project and dependencies ==" -ForegroundColor Cyan
& $venvPy -m pip install --upgrade pip
Check "pip upgrade"
& $venvPy -m pip install -e ".[dev]"
Check "pip install"

Write-Host "== 4/4 Running tests ==" -ForegroundColor Cyan
& $venvPy -m pytest -v
Check "pytest"

Write-Host ""
Write-Host "All done. Next time just activate the environment:" -ForegroundColor Green
Write-Host "    .venv\Scripts\Activate.ps1"
Write-Host "Demo without hardware:"
Write-Host "    python -m lora_monitor --replay examples\sample_log.txt"
