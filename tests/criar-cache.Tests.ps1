# Testa criar-cache-briefing-teste.ps1 sem tocar no cache real: a pasta vem de $TestDrive.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'criar-cache-briefing-teste.ps1'
}

Describe 'criar-cache-briefing-teste.ps1' {
    It 'grava o briefing de hoje na pasta de cache' {
        $anterior = $env:LOCALAPPDATA
        try {
            $env:LOCALAPPDATA = Join-Path $TestDrive 'LocalAppData'
            . $script:caminho
            $hoje = Get-Date -Format 'yyyy-MM-dd'
            $arquivo = Join-Path $env:LOCALAPPDATA "jarvis-casa\cache\briefing-$hoje.txt"
            Test-Path $arquivo | Should -BeTrue
            (Get-Content $arquivo -Raw) | Should -Match 'Briefing de teste'
        } finally {
            $env:LOCALAPPDATA = $anterior
        }
    }
}
