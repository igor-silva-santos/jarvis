# Loop de voz do jarvis-casa (apertar Enter para falar).
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
& "$raiz\.venv\Scripts\python.exe" -m voice.escutar @args
