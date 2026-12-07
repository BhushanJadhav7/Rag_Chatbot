# Launch FastAPI backend and Flask frontend locally using .venv
$ErrorActionPreference = "Stop"

$apiProc = Start-Process -FilePath ".venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "src.api.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -PassThru

Write-Host "FastAPI backend started on http://127.0.0.1:8000 (PID: $($apiProc.Id))"
Write-Host "Starting Flask frontend on http://127.0.0.1:5000 ..."

try {
    & ".venv\Scripts\python.exe" -m src.web.app
} finally {
    if (-not $apiProc.HasExited) {
        Stop-Process -Id $apiProc.Id -Force
        Write-Host "Stopped FastAPI backend."
    }
}
