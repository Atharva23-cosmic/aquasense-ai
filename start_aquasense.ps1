# Launch AquaSense AI (Backend FastAPI + Frontend Vite)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$nodeDir = Join-Path $env:LOCALAPPDATA "Programs\nodejs_lts"

if (Test-Path $nodeDir) {
    $env:PATH = "$nodeDir;$env:PATH"
}

Write-Host "Starting AquaSense AI FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath $venvPython -ArgumentList "-m uvicorn app.main:app --port 8000" -WorkingDirectory (Join-Path $root "backend") -PassThru

Write-Host "Starting AquaSense AI React frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Set-Location (Join-Path $root "frontend")
try {
    & npm.cmd run dev
} finally {
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
    }
}
