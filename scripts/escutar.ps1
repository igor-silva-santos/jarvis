# Loop de voz do jarvis-casa (fale Jarvis ou Ultron para ativar; Ctrl+C encerra).
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
& "$raiz\.venv\Scripts\python.exe" -m voice.escutar @args
