# Escolhe alto-falante (salva em config/audio.yaml).
param(
    [int]$Indice = -1,
    [string]$Nome = ""
)
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$python = Join-Path $raiz ".venv\Scripts\python.exe"

if ($Nome -ne "") {
    & $python -m voice.dispositivos --nome-saida $Nome
    exit $LASTEXITCODE
}
if ($Indice -ge 0) {
    & $python -m voice.dispositivos --saida $Indice
    exit $LASTEXITCODE
}

Write-Host "Alto-falantes (* = em uso):" -ForegroundColor Cyan
& $python -m voice.dispositivos --list-saida
Write-Host ""
Write-Host "Exemplos sem menu:"
Write-Host '  -Nome "USBAudio"     (fone USB)'
Write-Host '  -Nome "Sonar - Gaming"   (headset SteelSeries)'
Write-Host "  -Indice 5"
Write-Host ""
$escolha = Read-Host "Numero da saida OU parte do nome"
if ($escolha -match '^\d+$') {
    & $python -m voice.dispositivos --saida $escolha
} else {
    & $python -m voice.dispositivos --nome-saida $escolha
}
