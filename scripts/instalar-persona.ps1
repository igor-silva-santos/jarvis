# Copia personas/jarvis-pt.md para o OpenJarvis no WSL (digest e servidor).
$ErrorActionPreference = "Stop"

function ConvertTo-WslPath {
    param([Parameter(Mandatory)][string]$WindowsPath)
    $normal = $WindowsPath -replace '\\', '/'
    if ($normal -match '^([A-Za-z]):(.*)$') {
        $letra = $Matches[1].ToLower()
        $resto = $Matches[2]
        return "/mnt/$letra$resto"
    }
    return $normal
}

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$origem = Join-Path $repo "personas\jarvis-pt.md"
if (-not (Test-Path -LiteralPath $origem)) {
    Write-Error "Arquivo não encontrado: $origem"
    exit 1
}

$scriptSh = Join-Path $PSScriptRoot "instalar-persona.sh"
if (-not (Test-Path -LiteralPath $scriptSh)) {
    Write-Error "Falta o script: $scriptSh"
    exit 1
}

$origemWsl = ConvertTo-WslPath -WindowsPath (Resolve-Path -LiteralPath $origem).Path
$scriptWsl = ConvertTo-WslPath -WindowsPath (Resolve-Path -LiteralPath $scriptSh).Path

Write-Host "Origem: $origemWsl"

# Remove CRLF do .sh no Windows antes de executar (evita erro em set -e / pipefail).
$comando = "sed 's/`r`$//' '$scriptWsl' | bash -s -- '$origemWsl'"
wsl -d Ubuntu -u igor -- bash -lc "$comando"
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Dica: no PowerShell use jarvis.ps1 (nao digite persona= no terminal). Ex.:"
Write-Host '  powershell -ExecutionPolicy Bypass -File "...\jarvis-casa\scripts\jarvis.ps1" config path'
