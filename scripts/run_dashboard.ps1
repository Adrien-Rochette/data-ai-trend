param(
    [int]$Port = 8510,
    [string]$ApiUrl = "http://127.0.0.1:8010"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

$env:TREND_NEWS_API_URL = $ApiUrl
Set-Location $ProjectRoot
& $Python -m streamlit run dashboard/streamlit_app.py --server.port $Port --server.address 127.0.0.1
