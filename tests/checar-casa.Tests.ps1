# Testa checar-casa.ps1 sem falar com o Home Assistant de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'checar-casa.ps1'

    function Invoke-ChecarCasa {
        param([string] $Token, [string] $CorpoFalso)
        $modelo = @'
$env:JARVIS_HA_TOKEN = '__TOKEN__'
__CORPO__
& "__SCRIPT__"
exit $LASTEXITCODE
'@
        $comando = $modelo.Replace('__TOKEN__', $Token).Replace('__CORPO__', $CorpoFalso).Replace('__SCRIPT__', $script:caminho)
        $temp = Join-Path $env:TEMP ("checar-casa-" + [guid]::NewGuid().ToString('N') + ".ps1")
        Set-Content -Path $temp -Value $comando -Encoding UTF8
        try {
            $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp
            return [pscustomobject]@{ Codigo = $LASTEXITCODE; Saida = ($saida -join "`n") }
        } finally {
            Remove-Item $temp -Force -ErrorAction SilentlyContinue
        }
    }
}

Describe 'checar-casa.ps1' {
    It 'sai com 1 quando falta o token e não imprime segredo' {
        $r = Invoke-ChecarCasa '' 'function Invoke-WebRequest { throw "não deveria chamar" }'
        $r.Codigo | Should -Be 1
        $r.Saida | Should -Match 'FALTA JARVIS_HA_TOKEN'
        $r.Saida | Should -Not -Match 'Bearer'
    }

    It 'sai com 0 quando a API responde' {
        $r = Invoke-ChecarCasa 'segredo-de-teste' 'function Invoke-WebRequest { param($Uri, $Headers, [switch]$UseBasicParsing, $TimeoutSec) [pscustomobject]@{ StatusCode = 200 } }'
        $r.Codigo | Should -Be 0
        $r.Saida | Should -Match 'OK  Home Assistant /api/ \(200\)'
        $r.Saida | Should -Not -Match 'segredo-de-teste'
    }

    It 'sai com 1 quando a API não responde' {
        $r = Invoke-ChecarCasa 'segredo-de-teste' 'function Invoke-WebRequest { throw "sem conexao" }'
        $r.Codigo | Should -Be 1
        $r.Saida | Should -Match 'FALTA Home Assistant'
        $r.Saida | Should -Not -Match 'segredo-de-teste'
    }
}
