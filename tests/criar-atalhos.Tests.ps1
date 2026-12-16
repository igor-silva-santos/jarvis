# Testa criar-atalhos-pausa.ps1 com um WScript.Shell falso: nada é gravado na área de trabalho.

class AtalhoFalso {
    [string] $Caminho
    [string] $TargetPath
    [string] $Arguments
    [string] $WorkingDirectory
    [bool] $Salvo = $false

    [void] Save() {
        $this.Salvo = $true
    }
}

class ShellFalso {
    [System.Collections.Generic.List[AtalhoFalso]] $Atalhos

    ShellFalso() {
        $this.Atalhos = [System.Collections.Generic.List[AtalhoFalso]]::new()
    }

    [AtalhoFalso] CreateShortcut([string] $caminho) {
        $atalho = [AtalhoFalso]::new()
        $atalho.Caminho = $caminho
        $this.Atalhos.Add($atalho)
        return $atalho
    }
}

Describe 'criar-atalhos-pausa.ps1' {
    BeforeAll {
        $raiz = Split-Path -Parent $PSScriptRoot
        $script:shell = [ShellFalso]::new()
        Mock New-Object { $script:shell }
    }

    It 'cria os atalhos de pausar e iniciar apontando para os scripts' {
        $saida = . (Join-Path $raiz 'scripts/criar-atalhos-pausa.ps1')

        $script:shell.Atalhos.Count | Should -Be 2
        @($script:shell.Atalhos | ForEach-Object { Split-Path -Leaf $_.Caminho }) |
            Should -Be @('Pausar casa.lnk', 'Iniciar casa.lnk')

        foreach ($atalho in $script:shell.Atalhos) {
            $atalho.TargetPath | Should -Be 'powershell.exe'
            $atalho.Arguments | Should -Match '-ExecutionPolicy Bypass -File ".*\.ps1"'
            $atalho.WorkingDirectory | Should -Be $raiz
            $atalho.Salvo | Should -BeTrue
        }

        ($saida -join "`n") | Should -Match 'Atalho criado: .*Pausar casa\.lnk'
    }
}
