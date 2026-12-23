# Verifica se o OpenJarvis, o OpenUltron e o Ollama respondem no Windows.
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
$ultron = Testar-Url 'Ultron /health' 'http://127.0.0.1:8001/health'
$ollama = Testar-Url 'Ollama /api/tags' 'http://127.0.0.1:11434/api/tags'
if (-not $jarvis -and -not $ultron -and -not $ollama) {
    Write-Host ''
    Write-Host 'Suba os cérebros: scripts\iniciar-cerebros.ps1'
    exit 1
}
if (-not $jarvis) {
    Write-Host ''
    Write-Host 'OpenJarvis serve nao. Rode iniciar-cerebros.ps1 ou o jarvis serve na porta 8000.'
}
if (-not $ultron) {
    Write-Host ''
    Write-Host 'OpenUltron serve nao. Instale em JARVIS\OpenUltron e suba na porta 8001.'
}
exit 0
