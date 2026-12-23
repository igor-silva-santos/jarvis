# Testa jarvis.ps1 com um wsl falso no PATH: nada roda no WSL de verdade.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'jarvis.ps1'

    function Invoke-JarvisComWslFalso {
        param([string] $Argumentos)
        $pasta = Join-Path $TestDrive ("falso-" + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $pasta | Out-Null
        $registro = Join-Path $pasta 'wsl.txt'
        $corpo = "@echo %*>>`"$registro`""
        Set-Content -Path (Join-Path $pasta 'wsl.cmd') -Value $corpo -Encoding ascii

        $modelo = @'
$env:PATH = '__PASTA__;' + $env:PATH
& '__SCRIPT__' __ARGS__
'@
        $comando = $modelo.Replace('__PASTA__', $pasta)
        $comando = $comando.Replace('__SCRIPT__', $script:caminho)
        $comando = $comando.Replace('__ARGS__', $Argumentos)
        $temp = Join-Path $TestDrive ("rodar-" + [guid]::NewGuid().ToString('N') + ".ps1")
        Set-Content -Path $temp -Value $comando -Encoding UTF8

        & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp | Out-Null
        return (Get-Content $registro -Raw).Trim()
    }
}

Describe 'jarvis.ps1' {
    It 'chama o jarvis do Ubuntu com os argumentos pedidos' {
        Invoke-JarvisComWslFalso 'doctor' |
            Should -Be '-d Ubuntu -u igor -- /home/igor/.openjarvis/.venv/bin/jarvis doctor'
    }

    It 'repassa todos os argumentos' {
        Invoke-JarvisComWslFalso 'digest --text-only --fresh' |
            Should -Be '-d Ubuntu -u igor -- /home/igor/.openjarvis/.venv/bin/jarvis digest --text-only --fresh'
    }
}
