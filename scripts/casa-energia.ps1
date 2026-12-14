# Pausa e inicia o JARVIS e o Home Assistant nesta máquina.
# Pausar devolve memória, processador, placa de vídeo e rede ao Windows.

$script:DistroWsl = 'Ubuntu'
$script:UsuarioWsl = 'igor'
$script:ProcessosWindows = @('ollama', 'ollama app', 'Docker Desktop', 'com.docker.backend')
$script:Recipientes = @('homeassistant', 'home-assistant')

function Write-Acao {
    param([string] $Texto, [switch] $Simular)
    if ($Simular) {
        Write-Output "SIMULAR: $Texto"
        return
    }
    Write-Output $Texto
}

function Stop-ProcessoPeloNome {
    param([string] $Nome, [switch] $Simular)
    $achados = @(Get-Process -Name $Nome -ErrorAction SilentlyContinue)
    if ($achados.Count -eq 0) {
        Write-Acao "Nada rodando com o nome $Nome." -Simular:$Simular
        return
    }
    Write-Acao "Encerrando $Nome ($($achados.Count))." -Simular:$Simular
    if (-not $Simular) {
        $achados | Stop-Process -Force -ErrorAction SilentlyContinue
    }
}

function Stop-Recipientes {
    param([switch] $Simular)
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Acao 'Docker não está no PATH. Home Assistant em recipiente fica para quando você instalar.' -Simular:$Simular
        return
    }
    foreach ($nome in $script:Recipientes) {
        Write-Acao "Parando recipiente $nome, se existir." -Simular:$Simular
        if (-not $Simular) {
            docker stop $nome 2>$null | Out-Null
        }
    }
}

function Start-Recipientes {
    param([switch] $Simular)
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Acao 'Docker não está no PATH. Home Assistant não foi iniciado.' -Simular:$Simular
        return
    }
    foreach ($nome in $script:Recipientes) {
        Write-Acao "Iniciando recipiente $nome, se existir." -Simular:$Simular
        if (-not $Simular) {
            docker start $nome 2>$null | Out-Null
        }
    }
}

function Stop-Ubuntu {
    param([switch] $Simular)
    Write-Acao "Encerrando a distro $script:DistroWsl do WSL para devolver a memória ao Windows." -Simular:$Simular
    if (-not $Simular) {
        wsl --terminate $script:DistroWsl
    }
}

function Start-JarvisNoUbuntu {
    param([switch] $Simular)
    Write-Acao "Subindo o Ollama no Windows, na placa de vídeo, em 127.0.0.1:11434." -Simular:$Simular
    if ($Simular) {
        return
    }
    try {
        Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 3 | Out-Null
        Write-Acao 'Ollama já está no ar.'
        return
    } catch {
        Write-Acao 'Ollama parado. Abrindo o servidor.'
    }
    $exe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (-not (Test-Path -LiteralPath $exe)) {
        Write-Acao "Não achei o Ollama em $exe"
        return
    }
    Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden
    Start-Sleep -Seconds 3
}

function Invoke-PausarCasa {
    param([switch] $Simular)
    foreach ($nome in $script:ProcessosWindows) {
        Stop-ProcessoPeloNome -Nome $nome -Simular:$Simular
    }
    Stop-Recipientes -Simular:$Simular
    Stop-Ubuntu -Simular:$Simular
    Write-Acao 'Pausa pedida. Pode jogar ou trabalhar.' -Simular:$Simular
}

function Invoke-IniciarCasa {
    param([switch] $Simular)
    Start-JarvisNoUbuntu -Simular:$Simular
    Start-Recipientes -Simular:$Simular
    Write-Acao 'Partida pedida. O modelo pode levar um pouco até a primeira resposta.' -Simular:$Simular
}
