$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Create the virtual environment first; see README.md."
}
$env:OLLAMA_NO_CLOUD = "1"
$env:ANONYMIZED_TELEMETRY = "False"
$env:LANGSMITH_TRACING = "false"
& .\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
