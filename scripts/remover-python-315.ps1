# Remove só o Python 3.15 do usuário atual.
# Mantém o Python 3.13, o Python 2.7 e o Python Launcher.

$ErrorActionPreference = 'Stop'

$py315 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python315'
$python315 = Join-Path $py315 'python.exe'

Write-Output 'Pacotes Python visíveis pelo winget:'
winget list --name Python --accept-source-agreements

Write-Output 'Tentando desinstalar o pacote Python.Python.3.15.'
winget uninstall -e --id Python.Python.3.15 --disable-interactivity --accept-source-agreements
if ($LASTEXITCODE -ne 0) {
    Write-Output "winget não removeu o pacote (código $LASTEXITCODE). Seguindo pelo registro."
}

$chaves = @(
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
)

$entradas = @(Get-ItemProperty $chaves -ErrorAction SilentlyContinue | Where-Object {
    $_.DisplayName -match 'Python 3\.15' -and $_.DisplayName -notmatch 'Launcher'
})

$principal = $entradas | Where-Object { $_.DisplayName -match '\(64-bit\)' } | Select-Object -First 1
if ($principal) {
    $entradas = @($principal)
}

foreach ($entrada in $entradas) {
    $comando = $entrada.QuietUninstallString
    if (-not $comando) {
        $comando = $entrada.UninstallString
        if ($comando -and $comando -notmatch '/quiet') {
            $comando = "$comando /quiet"
        }
    }
    if (-not $comando) {
        Write-Output "Sem desinstalador para $($entrada.DisplayName)."
        continue
    }
    Write-Output "Desinstalando: $($entrada.DisplayName)"
    cmd.exe /c $comando
    if ($LASTEXITCODE -ne 0) {
        Write-Output "Desinstalador retornou $LASTEXITCODE para $($entrada.DisplayName)."
    }
}

if (Test-Path $python315) {
    Write-Output "A pasta ainda existe. Removendo $py315"
    Remove-Item -Recurse -Force $py315
}

if (Test-Path $python315) {
    Write-Error "O Python 3.15 continua em $python315"
    exit 1
}

Write-Output 'Python 3.15 removido.'
. (Join-Path $PSScriptRoot 'usar-python-313.ps1')
