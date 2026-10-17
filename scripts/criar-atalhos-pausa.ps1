# Cria dois atalhos na área de trabalho: Pausar casa e Iniciar casa.
$raiz = Split-Path -Parent $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell

$atalhos = @(
    @{ Nome = 'Pausar casa.lnk'; Script = 'pausar.ps1' },
    @{ Nome = 'Iniciar casa.lnk'; Script = 'iniciar.ps1' }
)

foreach ($item in $atalhos) {
    $caminho = Join-Path $desktop $item.Nome
    $atalho = $shell.CreateShortcut($caminho)
    $atalho.TargetPath = 'powershell.exe'
    $script = Join-Path $PSScriptRoot $item.Script
    $atalho.Arguments = "-ExecutionPolicy Bypass -File `"$script`""
    $atalho.WorkingDirectory = $raiz
    $atalho.Save()
    Write-Output "Atalho criado: $caminho"
}
