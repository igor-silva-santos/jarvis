# Testa o guarda do usar-python-313.ps1 sem tocar no PATH real:
# com LOCALAPPDATA redirecionado, o Python 3.13 "não existe" e o script deve sair sem gravar nada.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'usar-python-313.ps1'
}

Describe 'usar-python-313.ps1' {
    It 'sai com erro e não altera o PATH nem o PY_PYTHON quando o 3.13 não existe' {
        $antesPath = [Environment]::GetEnvironmentVariable('Path', 'User')
        $antesPy = [Environment]::GetEnvironmentVariable('PY_PYTHON', 'User')

        $local = Join-Path $TestDrive 'LocalAppData'
        $modelo = @'
$env:LOCALAPPDATA = '__LOCAL__'
& '__SCRIPT__'
exit $LASTEXITCODE
'@
        $comando = $modelo.Replace('__LOCAL__', $local).Replace('__SCRIPT__', $script:caminho)
        $temp = Join-Path $TestDrive 'rodar.ps1'
        Set-Content -Path $temp -Value $comando -Encoding UTF8

        $saida = & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp 2>&1

        $LASTEXITCODE | Should -Be 1
        ($saida -join "`n") | Should -Match 'Python 3.13 não encontrado'
        [Environment]::GetEnvironmentVariable('Path', 'User') | Should -Be $antesPath
        [Environment]::GetEnvironmentVariable('PY_PYTHON', 'User') | Should -Be $antesPy
    }
}
