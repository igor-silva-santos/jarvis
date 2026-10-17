# Botão de partida: sobe o JARVIS no Ubuntu e o Home Assistant, se já existir.
param([switch] $Simular)

. "$PSScriptRoot\casa-energia.ps1"
Invoke-IniciarCasa -Simular:$Simular
