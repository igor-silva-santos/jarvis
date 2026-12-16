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

Describe 'Modo real com tudo falso' {
    BeforeEach {
        $script:wslChamado = @()
        $script:dockerChamado = @()
        function wsl { $script:wslChamado += ($args -join ' '); $global:LASTEXITCODE = 0 }
        function docker { $script:dockerChamado += ($args -join ' '); $global:LASTEXITCODE = 0 }
    }

    It 'pausar encerra os processos, os recipientes e o WSL' {
        Mock Get-Process { @([pscustomobject]@{ Name = 'ollama' }) }
        Mock Stop-Process { }

        Invoke-PausarCasa | Out-Null

        Should -Invoke Stop-Process -Times 4 -Exactly
        $script:wslChamado | Should -Contain '--terminate Ubuntu'
        $script:dockerChamado | Should -Contain 'stop homeassistant'
        $script:dockerChamado | Should -Contain 'stop home-assistant'
    }

    It 'iniciar não abre outro Ollama quando ele já responde' {
        Mock Invoke-WebRequest { [pscustomobject]@{ StatusCode = 200 } }
        Mock Start-Process { }

        Invoke-IniciarCasa | Out-Null

        Should -Invoke Start-Process -Times 0 -Exactly
        $script:dockerChamado | Should -Contain 'start homeassistant'
        $script:dockerChamado | Should -Contain 'start home-assistant'
    }

    It 'iniciar abre o Ollama quando ele está parado' {
        Mock Invoke-WebRequest { throw 'fora do ar' }
        Mock Start-Process { }
        Mock Start-Sleep { }
        Mock Test-Path { $true }

        Invoke-IniciarCasa | Out-Null

        Should -Invoke Start-Process -Times 1 -Exactly
        Should -Invoke Start-Sleep -Times 1 -Exactly
    }
}
