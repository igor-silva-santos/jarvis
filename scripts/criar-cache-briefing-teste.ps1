# Briefing de teste para o «bom dia» (fora do repositório).
$pasta = Join-Path $env:LOCALAPPDATA "jarvis-casa\cache"
New-Item -ItemType Directory -Force -Path $pasta | Out-Null
$hoje = Get-Date -Format "yyyy-MM-dd"
$arquivo = Join-Path $pasta "briefing-$hoje.txt"
$texto = "Bom dia, senhor. Briefing de teste. Mantenha o foco no essencial."
Set-Content -Path $arquivo -Value $texto -Encoding utf8
Write-Host "Cache criado: $arquivo"
