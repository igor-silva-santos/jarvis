# Pausa e inicia o JARVIS e o Home Assistant nesta máquina.
# Pausar devolve memória, processador, placa de vídeo e rede ao Windows.

$script:DistroWsl = 'Ubuntu'
$script:UsuarioWsl = 'igor'
$script:BinarioJarvis = '/home/igor/.openjarvis/.venv/bin/jarvis'
$script:LogOpenJarvis = '/home/igor/.openjarvis/server.log'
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
    $comandoOllama = Get-Command ollama.exe -ErrorAction SilentlyContinue
    if ($comandoOllama) {
        $exe = $comandoOllama.Source
    } else {
        $exe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
        if (-not (Test-Path -LiteralPath $exe)) {
            $exe = Join-Path $env:USERPROFILE 'AppData\Local\Programs\Ollama\ollama.exe'
        }
    }
    if (-not (Test-Path -LiteralPath $exe)) {
        Write-Acao "Não achei o Ollama em $exe"
        return
    }
    Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden
    Start-Sleep -Seconds 3
}

function Start-OpenJarvisNoUbuntu {
    param([switch] $Simular)
    try {
        Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2 | Out-Null
        Write-Acao 'Servidor OpenJarvis jÃ¡ estÃ¡ no ar.' -Simular:$Simular
        return
    } catch {
        Write-Acao 'Subindo o servidor OpenJarvis no Ubuntu (WSL), sÃ³ em 127.0.0.1:8000.' -Simular:$Simular
    }
    if ($Simular) {
        return
    }
    # Sem sh -lc: o WSL perde aspas, o redirecionamento e o &, e o log nem nasce.
    # jarvis start desacopla o processo e grava em ~/.openjarvis/server.log.
    $saida = & wsl -d $script:DistroWsl -u $script:UsuarioWsl -- `
        $script:BinarioJarvis start --host 127.0.0.1 --port 8000 2>&1
    foreach ($linha in @($saida)) {
        if ($linha) {
            Write-Acao "$linha"
        }
    }
    $pronto = $false
    foreach ($tentativa in 1..20) {
        Start-Sleep -Seconds 1
        try {
            Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2 | Out-Null
            $pronto = $true
            break
        } catch {
        }
    }
    if ($pronto) {
        Write-Acao 'Servidor OpenJarvis pronto.'
    } else {
        Write-Acao "OpenJarvis nao respondeu. Confira $script:LogOpenJarvis no Ubuntu."
    }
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
    Start-OpenJarvisNoUbuntu -Simular:$Simular
    Start-Recipientes -Simular:$Simular
    Write-Acao 'Partida pedida. O modelo pode levar um pouco até a primeira resposta.' -Simular:$Simular
}
