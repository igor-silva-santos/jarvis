# Testes da montagem do PATH: só a lógica pura, sem ler nem escrever o ambiente.
BeforeAll {
    $raiz = Split-Path -Parent $PSScriptRoot
    . (Join-Path (Join-Path $raiz 'scripts') 'python-path.ps1')
}

Describe 'Normalizar' {
    It 'tira espaços e barra final e ignora maiúsculas' {
        Normalizar ' C:\Python313\ ' | Should -Be 'c:\python313'
    }
}

Describe 'Montar-NovaListaPath' {
    It 'coloca os caminhos novos na frente e mantém o resto na ordem' {
        $novo = Montar-NovaListaPath -PathAtual 'C:\Windows;C:\Ferramentas' -Retirar @() -ColocarNaFrente @('C:\Python313', 'C:\Python313\Scripts')
        ($novo -join ';') | Should -Be 'C:\Python313;C:\Python313\Scripts;C:\Windows;C:\Ferramentas'
    }

    It 'remove as entradas repetidas ignorando maiúsculas, espaços e barra final' {
        $novo = Montar-NovaListaPath -PathAtual 'C:\Windows; c:\python313\;C:\Python315' -Retirar @('c:\python313', 'c:\python315') -ColocarNaFrente @('C:\Python313')
        ($novo -join ';') | Should -Be 'C:\Python313;C:\Windows'
    }

    It 'aceita PATH vazio' {
        $novo = Montar-NovaListaPath -PathAtual '' -Retirar @() -ColocarNaFrente @('C:\Python313')
        ($novo -join ';') | Should -Be 'C:\Python313'
    }

    It 'ignora segmentos vazios' {
        $novo = Montar-NovaListaPath -PathAtual 'a;;b;' -Retirar @() -ColocarNaFrente @('x')
        ($novo -join ';') | Should -Be 'x;a;b'
    }
}
