# Coloca o Python 3.13 na frente do PATH do usuário e deixa o py launcher nele.
# Tira o Python 3.15 do PATH. Não apaga a pasta dele.

$ErrorActionPreference = 'Stop'

$py313 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313'
$py313Scripts = Join-Path $py313 'Scripts'
$py315 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python315'
$py315Scripts = Join-Path $py315 'Scripts'
$python313 = Join-Path $py313 'python.exe'

if (-not (Test-Path $python313)) {
    Write-Error "Python 3.13 não encontrado em $python313"
    exit 1
}

function Normalizar([string]$caminho) {
    return $caminho.Trim().TrimEnd('\').ToLowerInvariant()
}

$retirar = @(
    (Normalizar $py313),
    (Normalizar $py313Scripts),
    (Normalizar $py315),
    (Normalizar $py315Scripts)
)

$bruto = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $bruto) {
    $bruto = ''
}

$filtradas = @(
    $bruto -split ';' | Where-Object {
        $_ -and ($_.Trim() -ne '') -and ($retirar -notcontains (Normalizar $_))
    }
)

$novaLista = @($py313, $py313Scripts) + $filtradas

[Environment]::SetEnvironmentVariable('Path', ($novaLista -join ';'), 'User')
[Environment]::SetEnvironmentVariable('PY_PYTHON', '3.13', 'User')

Write-Output 'Python 3.13 ficou na frente do PATH do usuário.'
Write-Output "PY_PYTHON=$([Environment]::GetEnvironmentVariable('PY_PYTHON', 'User'))"
Write-Output 'Entradas de Python no PATH do usuário, nesta ordem:'
[Environment]::GetEnvironmentVariable('Path', 'User') -split ';' |
    Where-Object { $_ -match 'Python' } |
    ForEach-Object { Write-Output $_ }
Write-Output 'Feche todas as janelas do Terminal e abra uma nova pelo menu Iniciar.'
