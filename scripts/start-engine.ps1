Set-Location $PSScriptRoot\..

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Python not found. Install Python 3.11+ from https://www.python.org/downloads/"
        exit 1
    }
    .\.venv\Scripts\pip install -r requirements.txt
}

Write-Host "Starting AI Play Game Engine on http://127.0.0.1:8765"
.\.venv\Scripts\python main.py @args
