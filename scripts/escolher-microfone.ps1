# Escolhe microfone (salva em config/audio.yaml).
param(
    [int]$Indice = -1,
    [string]$Nome = ""
)
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$python = Join-Path $raiz ".venv\Scripts\python.exe"

if ($Nome -ne "") {
    & $python -m voice.dispositivos --nome $Nome
    exit $LASTEXITCODE
}
if ($Indice -ge 0) {
    & $python -m voice.dispositivos --entrada $Indice
    exit $LASTEXITCODE
}

Write-Host "Microfones (* = em uso):" -ForegroundColor Cyan
& $python -m voice.dispositivos --list
Write-Host ""
Write-Host "Ou use: -Nome USBAudio   ou   -Indice 2"
Write-Host ""
$escolha = Read-Host "Número do microfone OU parte do nome (ex.: USBAudio)"
if ($escolha -match '^\d+$') {
    & $python -m voice.dispositivos --entrada $escolha
} else {
    & $python -m voice.dispositivos --nome $escolha
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host ""
Write-Host "Teste de escuta (fale quando começar a gravar):" -ForegroundColor Cyan
& $python -m voice.dispositivos --teste
