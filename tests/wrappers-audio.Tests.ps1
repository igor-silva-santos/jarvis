# Testa os wrappers de áudio com um python falso: nada toca no áudio de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }

    function Invoke-WrapperComPythonFalso {
        param([string] $Wrapper, [string] $Argumentos = '', [int] $CodigoSaida = 0)
        $pasta = Join-Path $TestDrive ("falso-" + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $pasta | Out-Null
        $registro = Join-Path $pasta 'chamadas.txt'
        $falso = Join-Path $pasta 'python-falso.cmd'
        # O espaço antes do >> evita que um argumento terminado em dígito vire "2>>" (stderr no cmd).
        Set-Content -Path $falso -Value "@echo %* >>`"$registro`"`r`n@exit /b $CodigoSaida" -Encoding ascii

        $modelo = @'
function Join-Path {
    param($Path, $ChildPath)
    if ($ChildPath -like '*python.exe') { '__FALSO__' }
    else { Microsoft.PowerShell.Management\Join-Path $Path $ChildPath }
}
& '__SCRIPT__' __ARGS__
exit $LASTEXITCODE
'@
        $comando = $modelo.Replace('__FALSO__', $falso)
        $comando = $comando.Replace('__SCRIPT__', (Join-Path (Join-Path $raiz 'scripts') $Wrapper))
        $comando = $comando.Replace('__ARGS__', $Argumentos)
        $temp = Join-Path $TestDrive ("rodar-" + [guid]::NewGuid().ToString('N') + ".ps1")
        Set-Content -Path $temp -Value $comando -Encoding UTF8

        & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp | Out-Null
        return [pscustomobject]@{
            Codigo   = $LASTEXITCODE
            Chamadas = @(Get-Content $registro | ForEach-Object { $_.Trim() })
        }
    }
}

Describe 'escolher-microfone.ps1' {
    It 'escolhe por nome' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'escolher-microfone.ps1' -Argumentos '-Nome USBAudio'
        ($r.Chamadas -join '|') | Should -Be '-m voice.dispositivos --nome USBAudio'
    }

    It 'escolhe por índice' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'escolher-microfone.ps1' -Argumentos '-Indice 2'
        ($r.Chamadas -join '|') | Should -Be '-m voice.dispositivos --entrada 2'
    }

    It 'propaga o código de saída do python' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'escolher-microfone.ps1' -Argumentos '-Nome X' -CodigoSaida 3
        $r.Codigo | Should -Be 3
    }
}

Describe 'escolher-saida.ps1' {
    It 'escolhe a saída por nome' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'escolher-saida.ps1' -Argumentos '-Nome Fone'
        ($r.Chamadas -join '|') | Should -Be '-m voice.dispositivos --nome-saida Fone'
    }

    It 'escolhe a saída por índice' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'escolher-saida.ps1' -Argumentos '-Indice 5'
        ($r.Chamadas -join '|') | Should -Be '-m voice.dispositivos --saida 5'
    }
}

Describe 'listar-audio.ps1' {
    It 'lista o atual, os microfones e as saídas' {
        $r = Invoke-WrapperComPythonFalso -Wrapper 'listar-audio.ps1'
        ($r.Chamadas -join '|') | Should -Be '-m voice.dispositivos --atual|-m voice.dispositivos --list|-m voice.dispositivos --list-saida'
    }
}
