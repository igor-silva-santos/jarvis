# Grava uns 30 s da sua voz para o motor clone. O WAV fica fora do repositório.
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$python = Join-Path $raiz ".venv\Scripts\python.exe"
& $python -m voice.gravar_amostra @args
exit $LASTEXITCODE
