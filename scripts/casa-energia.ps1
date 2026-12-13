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
    $comando = @'
export CUDA_VISIBLE_DEVICES=-1
if command -v ollama >/dev/null 2>&1; then
  nohup ollama serve >/tmp/ollama-casa.log 2>&1 &
fi
if command -v jarvis >/dev/null 2>&1; then
  nohup jarvis serve --host 127.0.0.1 --port 8000 >/tmp/jarvis-casa.log 2>&1 &
else
  echo "jarvis ainda não está instalado"
fi
'@
    Write-Acao "Abrindo o Ubuntu e subindo Ollama na CPU e o servidor do JARVIS em 127.0.0.1:8000." -Simular:$Simular
    if (-not $Simular) {
        wsl -d $script:DistroWsl -u $script:UsuarioWsl -- bash -lc $comando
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
    Start-Recipientes -Simular:$Simular
    Write-Acao 'Partida pedida. O modelo pode levar um pouco até a primeira resposta.' -Simular:$Simular
}
