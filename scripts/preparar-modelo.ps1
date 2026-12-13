# Garante os modelos no Ollama do Windows (a placa de vídeo fica com ele).
$ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
Write-Host 'Conferindo os modelos no Ollama do Windows...'
& $ollama list
& $ollama pull qwen3.5:2b
& $ollama pull qwen3.5:4b
Write-Host 'Pronto. O chat local usa http://127.0.0.1:11434'
