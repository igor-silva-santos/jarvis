# Testa preparar-modelo.ps1 com um ollama falso: nenhum modelo é baixado.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    $script:exe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { 'pwsh' } else { 'powershell' }
    $script:caminho = Join-Path (Join-Path $raiz 'scripts') 'preparar-modelo.ps1'
}

Describe 'preparar-modelo.ps1' {
    It 'confere a lista e baixa os modelos 2b e 4b' {
        $falso = Join-Path $TestDrive 'ollama-falso.cmd'
        $registro = Join-Path $TestDrive 'chamadas.txt'
        Set-Content -Path $falso -Value "@echo %*>>`"$registro`"" -Encoding ascii

        $modelo = @'
function Join-Path { param($Path, $ChildPath) '__FALSO__' }
& '__SCRIPT__'
'@
        $comando = $modelo.Replace('__FALSO__', $falso).Replace('__SCRIPT__', $script:caminho)
        $temp = Join-Path $TestDrive 'rodar.ps1'
        Set-Content -Path $temp -Value $comando -Encoding UTF8

        & $script:exe -NoProfile -ExecutionPolicy Bypass -File $temp

        $chamadas = @(Get-Content $registro | ForEach-Object { $_.Trim() })
        $chamadas | Should -Be @('list', 'pull qwen3.5:2b', 'pull qwen3.5:4b')
    }
}
