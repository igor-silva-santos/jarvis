# Verifica se o Jarvis (WSL) e o Ollama respondem no Windows.
function Testar-Url {
    param([string] $Nome, [string] $Url)
    try {
        $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
        Write-Host "OK  $Nome ($($r.StatusCode))"
        return $true
    } catch {
        Write-Host "FALTA $Nome - $Url"
        return $false
    }
}

$jarvis = Testar-Url 'Jarvis /health' 'http://127.0.0.1:8000/health'
$ollama = Testar-Url 'Ollama /api/tags' 'http://127.0.0.1:11434/api/tags'
if (-not $jarvis -and -not $ollama) {
    Write-Host ''
    Write-Host 'Suba a casa: scripts\iniciar.ps1 ou o atalho Iniciar casa.'
    exit 1
}
if (-not $jarvis) {
    Write-Host ''
    Write-Host 'Ollama no ar; Jarvis serve nao. Rode iniciar.ps1 de novo ou no Ubuntu: jarvis serve na porta 8000.'
}
exit 0
