# Sobe OpenJarvis (8000) e OpenUltron (8001), só em 127.0.0.1.
# O orb do Ultron não é aberto: o microfone fica com o loop do jarvis-casa.
param([switch] $Simular)

. "$PSScriptRoot\casa-energia.ps1"

function Write-Cerebro {
    param([string] $Texto)
    if ($Simular) {
        Write-Output "SIMULAR: $Texto"
        return
    }
    Write-Output $Texto
}

function Testar-Saude {
    param([string] $Url)
    try {
        Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch {
        return $false
    }
}

Invoke-IniciarCasa -Simular:$Simular

$pastaUltron = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'OpenUltron'
$pythonUltron = Join-Path $pastaUltron '.venv\Scripts\python.exe'

if ($Simular) {
    Write-Cerebro 'Conferiria o OpenUltron em 127.0.0.1:8001 e subiria o serve se a pasta existir.'
} elseif (Testar-Saude 'http://127.0.0.1:8001/health') {
    Write-Cerebro 'Servidor OpenUltron já está no ar em 127.0.0.1:8001.'
} elseif (-not (Test-Path -LiteralPath $pythonUltron)) {
    Write-Cerebro "OpenUltron ainda não está instalado em $pastaUltron."
} else {
    Write-Cerebro 'Subindo o servidor OpenUltron em 127.0.0.1:8001, sem o orb.'
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($uv) {
        Start-Process -FilePath $uv.Source -ArgumentList @(
            'run', 'ultron', 'serve', '--host', '127.0.0.1', '--port', '8001'
        ) -WorkingDirectory $pastaUltron -WindowStyle Hidden
    } else {
        $exe = Join-Path $pastaUltron '.venv\Scripts\ultron.exe'
        Start-Process -FilePath $exe -ArgumentList @(
            'serve', '--host', '127.0.0.1', '--port', '8001'
        ) -WorkingDirectory $pastaUltron -WindowStyle Hidden
    }
    Start-Sleep -Seconds 3
    if (Testar-Saude 'http://127.0.0.1:8001/health') {
        Write-Cerebro 'Servidor OpenUltron pronto.'
    } else {
        Write-Cerebro 'OpenUltron não respondeu. Confira a janela ou o log da instalação.'
    }
}

Write-Cerebro 'Cérebros pedidos. Fale Jarvis ou Ultron no loop de voz.'
