# Atalho para o OpenUltron clonado ao lado do jarvis-casa.
# Não edita o fonte do Ultron: só entra na pasta e repassa os argumentos.
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $ArgsUltron
)

$pasta = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'OpenUltron'
if (-not (Test-Path -LiteralPath (Join-Path $pasta '.venv\Scripts\python.exe'))) {
    Write-Output "OpenUltron ainda não está instalado em $pasta"
    Write-Output 'Clone e instale com os comandos do README, depois rode de novo.'
    exit 1
}

Set-Location $pasta
$uv = Get-Command uv -ErrorAction SilentlyContinue
if ($uv) {
    & uv run ultron @ArgsUltron
    exit $LASTEXITCODE
}

$exe = Join-Path $pasta '.venv\Scripts\ultron.exe'
if (Test-Path -LiteralPath $exe) {
    & $exe @ArgsUltron
    exit $LASTEXITCODE
}

Write-Output 'Não achei uv nem .venv\Scripts\ultron.exe. Confira a instalação do OpenUltron.'
exit 1
