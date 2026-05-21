param(
    [int]$Port = 8010
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

Set-Location $ProjectRoot
& $Python -m uvicorn trend_news_ai.api:app --host 127.0.0.1 --port $Port --reload

