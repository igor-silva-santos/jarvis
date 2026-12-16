# Testes dos modos -Simular: nada é executado de verdade (sem WSL, Docker ou processos).
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    . (Join-Path (Join-Path $raiz 'scripts') 'casa-energia.ps1')
}

Describe 'Invoke-PausarCasa -Simular' {
    It 'anuncia o encerramento do WSL' {
        $saida = (Invoke-PausarCasa -Simular) -join "`n"
        $saida | Should -Match 'SIMULAR:.*WSL'
    }

    It 'termina com o aviso de pausa' {
        $saida = (Invoke-PausarCasa -Simular) -join "`n"
        $saida | Should -Match 'SIMULAR: Pausa pedida'
    }

    It 'não encerra nenhum processo de verdade' {
        Mock Stop-Process { }
        Invoke-PausarCasa -Simular | Out-Null
        Should -Invoke Stop-Process -Times 0 -Exactly
    }

    It 'não chama o wsl nem o docker' {
        function wsl { throw 'wsl foi chamado no modo -Simular' }
        function docker { throw 'docker foi chamado no modo -Simular' }
        { Invoke-PausarCasa -Simular } | Should -Not -Throw
        { Invoke-IniciarCasa -Simular } | Should -Not -Throw
    }
}

Describe 'Invoke-IniciarCasa -Simular' {
    It 'anuncia a subida do Ollama em 127.0.0.1' {
        $saida = (Invoke-IniciarCasa -Simular) -join "`n"
        $saida | Should -Match 'SIMULAR: Subindo o Ollama no Windows'
        $saida | Should -Match '127.0.0.1:11434'
    }

    It 'termina com o aviso de partida' {
        $saida = (Invoke-IniciarCasa -Simular) -join "`n"
        $saida | Should -Match 'SIMULAR: Partida pedida'
    }
}
