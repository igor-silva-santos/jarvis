# Testes dos modos -Simular: nada é executado de verdade (sem WSL, Docker ou processos).
$raiz = Split-Path -Parent $PSScriptRoot
. (Join-Path (Join-Path $raiz 'scripts') 'casa-energia.ps1')

Describe 'Invoke-PausarCasa -Simular' {
    It 'anuncia o encerramento do WSL' {
        $saida = (Invoke-PausarCasa -Simular) -join "`n"
        $saida | Should Match 'SIMULAR:.*WSL'
    }

    It 'termina com o aviso de pausa' {
        $saida = (Invoke-PausarCasa -Simular) -join "`n"
        $saida | Should Match 'SIMULAR: Pausa pedida'
    }
}

Describe 'Invoke-IniciarCasa -Simular' {
    It 'anuncia a subida do servidor em 127.0.0.1' {
        $saida = (Invoke-IniciarCasa -Simular) -join "`n"
        $saida | Should Match 'SIMULAR: Abrindo o Ubuntu'
        $saida | Should Match '127.0.0.1:8000'
    }

    It 'termina com o aviso de partida' {
        $saida = (Invoke-IniciarCasa -Simular) -join "`n"
        $saida | Should Match 'SIMULAR: Partida pedida'
    }
}
