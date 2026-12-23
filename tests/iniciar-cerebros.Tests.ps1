# Testa iniciar-cerebros.ps1 em modo -Simular: nada sobe de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'iniciar-cerebros.ps1'
}

Describe 'iniciar-cerebros.ps1 -Simular' {
    It 'anuncia a partida dos cérebros sem executar de verdade' {
        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $script:caminho -Simular
        $LASTEXITCODE | Should -Be 0
        $texto = $saida -join "`n"
        $texto | Should -Match 'SIMULAR: Partida pedida'
        $texto | Should -Match 'SIMULAR: Cérebros pedidos'
        @($saida | Where-Object { $_ -and $_ -notmatch '^SIMULAR: ' }) | Should -BeNullOrEmpty
    }
}
