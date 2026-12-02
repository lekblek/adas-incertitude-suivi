# Démo locale (prototype de recherche, PAS un ADAS). API sur 127.0.0.1:8000, interface sur 127.0.0.1:4200.
$root = Split-Path -Parent $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root'; .\.venv\Scripts\python.exe -m uvicorn adas_uncertainty.api.main:app --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root\frontend'; npm start -- --host 127.0.0.1"
Write-Host "Interface : http://127.0.0.1:4200  |  API : http://127.0.0.1:8000/docs"
