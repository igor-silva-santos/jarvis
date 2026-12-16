# Lógica pura de montagem do PATH do usuário, separada para poder ser testada.
# Não lê nem escreve variáveis de ambiente: só calcula listas.

function Normalizar {
    param([string] $Caminho)
    return $Caminho.Trim().TrimEnd('\').ToLowerInvariant()
}

function Montar-NovaListaPath {
    param(
        [string] $PathAtual,
        [string[]] $Retirar,
        [string[]] $ColocarNaFrente
    )
    if (-not $PathAtual) {
        $PathAtual = ''
    }
    $filtradas = @(
        $PathAtual -split ';' | Where-Object {
            $_ -and ($_.Trim() -ne '') -and ($Retirar -notcontains (Normalizar $_))
        }
    )
    return @($ColocarNaFrente) + $filtradas
}
