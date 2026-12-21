# Confere se o Home Assistant responde. Não imprime o token.
$raiz = Split-Path -Parent $PSScriptRoot
$url = 'http://127.0.0.1:8123'
$yaml = Join-Path (Join-Path $raiz 'config') 'casa.yaml'
if (Test-Path -LiteralPath $yaml) {
    foreach ($linha in Get-Content -LiteralPath $yaml) {
        $texto = ($linha -split '#', 2)[0].Trim()
        if ($texto -like 'url:*') {
            $url = $texto.Substring(4).Trim().TrimEnd('/')
        }
    }
}

$token = [string] $env:JARVIS_HA_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) {
    Write-Host 'FALTA JARVIS_HA_TOKEN. Defina a variável fora do repositório.'
    exit 1
}

$alvo = "$url/api/"
try {
    $pedido = @{
        Uri             = $alvo
        Headers         = @{ Authorization = "Bearer $token" }
        UseBasicParsing = $true
        TimeoutSec      = 5
    }
    $r = Invoke-WebRequest @pedido
    Write-Host "OK  Home Assistant /api/ ($($r.StatusCode))"
    exit 0
} catch {
    Write-Host "FALTA Home Assistant /api/ - $alvo"
    exit 1
}
