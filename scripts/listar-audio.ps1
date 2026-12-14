# Lista microfones e saídas configurados no JARVIS.
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$python = Join-Path $raiz ".venv\Scripts\python.exe"
& $python -m voice.dispositivos --atual
Write-Host ""
Write-Host "--- Microfones ---"
& $python -m voice.dispositivos --list
Write-Host ""
Write-Host "--- Alto-falantes ---"
& $python -m voice.dispositivos --list-saida
