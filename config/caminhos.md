# Caminhos do OpenJarvis nesta máquina

A configuração em uso está no Ubuntu (WSL2):

`/home/igor/.openjarvis/config.toml`

No Windows, o mesmo arquivo aparece em:

`\\wsl$\Ubuntu\home\igor\.openjarvis\config.toml`

Há uma cópia anterior em `config.toml.backup-fase3`, na mesma pasta.

O modelo escolhido na Fase 3 é `qwen3.5:4b`. O servidor escuta só em `127.0.0.1`, porta `8000`. O analytics está desligado.

O binário em uso no Ubuntu é `/home/igor/.openjarvis/.venv/bin/jarvis`.

O OpenUltron, quando instalado, fica em `E:\Dados\Documents\gitlab-igordasilvasantos38\JARVIS\OpenUltron` e o servidor dele escuta em `127.0.0.1:8001`, para não brigar com a porta 8000 do OpenJarvis.

No `[digest]` do `config.toml`, use `persona = "jarvis-pt"` e `honorific = "senhor"` (arquivo instalado por `scripts/instalar-persona.ps1`). Isso **não** é comando do PowerShell — é linha dentro do TOML.
