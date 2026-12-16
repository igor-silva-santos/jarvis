# Testa instalar-persona.ps1 com um wsl falso no PATH: nada roda no WSL de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'instalar-persona.ps1'

    function Invoke-InstalarPersonaComWslFalso {
        $pasta = Join-Path $TestDrive ("falso-" + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $pasta | Out-Null
        $registro = Join-Path $pasta 'wsl.txt'
        $corpo = "@echo %*>>`"$registro`""
        Set-Content -Path (Join-Path $pasta 'wsl.cmd') -Value $corpo -Encoding ascii

        $modelo = @'
$env:PATH = '__PASTA__;' + $env:PATH
. '__SCRIPT__'
Write-Output ('WSLPATH=' + (ConvertTo-WslPath -WindowsPath 'D:\Pasta Com Espaco\arquivo.md'))
'@
        $comando = $modelo.Replace('__PASTA__', $pasta).Replace('__SCRIPT__', $script:caminho)
        $temp = Join-Path $TestDrive ("rodar-" + [guid]::NewGuid().ToString('N') + ".ps1")
        Set-Content -Path $temp -Value $comando -Encoding UTF8

        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp
        return [pscustomobject]@{
            Chamada = (Get-Content $registro -Raw).Trim()
            Saida   = ($saida -join "`n")
        }
    }
}

Describe 'instalar-persona.ps1' {
    It 'chama o wsl com os caminhos convertidos para o WSL' {
        $r = Invoke-InstalarPersonaComWslFalso
        $r.Chamada | Should -Match '-d Ubuntu -u igor -- bash -lc'
        $r.Chamada | Should -Match '/mnt/[a-z]/.*scripts/instalar-persona.sh'
        $r.Chamada | Should -Match '/mnt/[a-z]/.*personas/jarvis-pt.md'
    }

    It 'converte a letra da unidade e as barras' {
        $r = Invoke-InstalarPersonaComWslFalso
        $r.Saida | Should -Match 'WSLPATH=/mnt/d/Pasta Com Espaco/arquivo.md'
        $r.Saida | Should -Match 'Origem: /mnt/[a-z]/'
    }
}
