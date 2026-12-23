# Testa checar-cerebro.ps1 com um Invoke-WebRequest falso, em processo filho
# (o script termina com exit; o processo filho isola o código de saída).
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'checar-cerebro.ps1'

    function Invoke-ScriptComWebFalsa {
        param([string] $CorpoFalso)
        $modelo = @'
__CORPO__
& "__SCRIPT__"
exit $LASTEXITCODE
'@
        $comando = $modelo.Replace('__CORPO__', $CorpoFalso).Replace('__SCRIPT__', $script:caminho)
        $temp = Join-Path $env:TEMP ("checar-cerebro-" + [guid]::NewGuid().ToString('N') + ".ps1")
        Set-Content -Path $temp -Value $comando -Encoding UTF8
        try {
            $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp
            return [pscustomobject]@{ Codigo = $LASTEXITCODE; Saida = ($saida -join "`n") }
        } finally {
            Remove-Item $temp -Force -ErrorAction SilentlyContinue
        }
    }
}

Describe 'checar-cerebro.ps1' {
    It 'sai com 0 e mostra OK quando os dois serviços respondem' {
        $r = Invoke-ScriptComWebFalsa 'function Invoke-WebRequest { param($Uri, [switch]$UseBasicParsing, $TimeoutSec) [pscustomobject]@{ StatusCode = 200 } }'
        $r.Codigo | Should -Be 0
        $r.Saida | Should -Match 'OK  Jarvis /health \(200\)'
        $r.Saida | Should -Match 'OK  Ultron /health \(200\)'
        $r.Saida | Should -Match 'OK  Ollama /api/tags \(200\)'
    }

    It 'sai com 1 e manda subir a casa quando nada responde' {
        $r = Invoke-ScriptComWebFalsa 'function Invoke-WebRequest { throw "sem conexao" }'
        $r.Codigo | Should -Be 1
        $r.Saida | Should -Match 'FALTA Jarvis /health'
        $r.Saida | Should -Match 'iniciar-cerebros'
    }

    It 'sai com 0 e avisa que só o Ollama está no ar' {
        $r = Invoke-ScriptComWebFalsa 'function Invoke-WebRequest { param($Uri, [switch]$UseBasicParsing, $TimeoutSec) if ($Uri -like "*11434*") { [pscustomobject]@{ StatusCode = 200 } } else { throw "sem conexao" } }'
        $r.Codigo | Should -Be 0
        $r.Saida | Should -Match 'OpenJarvis serve nao'
    }
}
