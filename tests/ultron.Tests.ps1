# Testa ultron.ps1 quando a pasta OpenUltron ainda não existe.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'ultron.ps1'
}

Describe 'ultron.ps1' {
    It 'avisa se o OpenUltron ainda não foi instalado' {
        $pasta = Join-Path (Split-Path -Parent $raiz) 'OpenUltron'
        $python = Join-Path $pasta '.venv\Scripts\python.exe'
        if (Test-Path -LiteralPath $python) {
            Set-ItResult -Skipped -Because 'OpenUltron já está instalado nesta máquina'
            return
        }
        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $script:caminho --version
        $LASTEXITCODE | Should -Be 1
        ($saida -join "`n") | Should -Match 'ainda não está instalado'
    }
}
