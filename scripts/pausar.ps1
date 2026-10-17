# Botão de pausa: solta processador, memória, placa de vídeo e rede.
param([switch] $Simular)

. "$PSScriptRoot\casa-energia.ps1"
Invoke-PausarCasa -Simular:$Simular
