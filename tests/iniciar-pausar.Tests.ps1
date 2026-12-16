# Testes dos atalhos iniciar.ps1 e pausar.ps1 em modo -Simular: nada é executado de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
}

Describe 'iniciar.ps1 -Simular' {
    It 'anuncia a partida e só imprime linhas de simulação' {
        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz 'scripts/iniciar.ps1') -Simular
        $LASTEXITCODE | Should -Be 0
        ($saida -join "`n") | Should -Match 'SIMULAR: Partida pedida'
        @($saida | Where-Object { $_ -and $_ -notmatch '^SIMULAR: ' }) | Should -BeNullOrEmpty
    }
}

Describe 'pausar.ps1 -Simular' {
    It 'anuncia a pausa e só imprime linhas de simulação' {
        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $raiz 'scripts/pausar.ps1') -Simular
        $LASTEXITCODE | Should -Be 0
        ($saida -join "`n") | Should -Match 'SIMULAR: Pausa pedida'
        @($saida | Where-Object { $_ -and $_ -notmatch '^SIMULAR: ' }) | Should -BeNullOrEmpty
    }
}
