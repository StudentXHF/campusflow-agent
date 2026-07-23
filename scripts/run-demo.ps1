param(
  [int]$Port = 8000
)

$serviceRoot = Resolve-Path (Join-Path $PSScriptRoot '..\agent-service')
Set-Location $serviceRoot

if (-not (Test-Path '.\.venv\Scripts\python.exe')) {
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
}

Write-Host "CampusFlow API: http://127.0.0.1:$Port/docs"
& .\.venv\Scripts\python.exe -m uvicorn campusflow.api:app --host 0.0.0.0 --port $Port
