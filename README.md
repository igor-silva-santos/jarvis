# jarvis-casa

O corpo do JARVIS pessoal: ouvidos, voz, duas palmas e o loop de voz em português.

O cérebro é o [OpenJarvis](https://github.com/SWE-agent/OpenJarvis) rodando localmente (modelo no Ollama, servidor só em `127.0.0.1`). O `jarvis-casa` cuida do que o OpenJarvis ainda não faz bem: escuta, fala, ativação por palmas e o pedido «bom dia». Os dois conversam só por HTTP local ou linha de comando.

```
duas palmas -> jarvis-casa (escuta) -> OpenJarvis (modelo e briefing) -> jarvis-casa (voz) -> alto-falante
```

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `scripts/` | Scripts em PowerShell (ligar/pausar a casa) e Python (medição de modelos, checagem de linhas) |
| `tests/` | Testes do pytest |
| `docs/` | Guia completo passo a passo (`GUIA-JARVIS.md`) |
| `config/` | Caminhos da configuração do OpenJarvis nesta máquina |
| `personas/`, `voice/`, `clap/` | Persona em português, voz e detecção de palmas (fases futuras) |
| `PLANO.md` | Plano por fases, com o «Pronto quando» de cada uma |

## Requisitos

- Windows 10 1809+ com PowerShell
- Python 3.10 a 3.13 (o 3.14+ ainda não tem pacotes numpy para Windows)
- git no PATH
- Opcional: WSL2 com Ubuntu (onde o OpenJarvis é instalado), Ollama e Docker (Home Assistant)

## Instalar

```
git clone https://github.com/igor-silva-santos/jarvis.git
cd jarvis
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

## Rodar

Ligar a casa (Ollama na CPU + servidor do JARVIS em `127.0.0.1:8000` + Home Assistant, se existir):

```
powershell -ExecutionPolicy Bypass -File scripts\iniciar.ps1
```

Pausar a casa e devolver processador, memória, placa de vídeo e rede ao Windows:

```
powershell -ExecutionPolicy Bypass -File scripts\pausar.ps1
```

Os dois aceitam `-Simular` para mostrar o que fariam sem fazer nada.

Comando do OpenJarvis direto do Windows (via Ubuntu):

```
powershell -ExecutionPolicy Bypass -File scripts\jarvis.ps1 doctor
```

Medir modelos no Ollama (precisa do Ollama rodando em `127.0.0.1:11434`):

```
python scripts/avaliar-modelos.py
```

## Qualidade

```
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
python scripts/checar_linhas.py
powershell -ExecutionPolicy Bypass -Command "Invoke-Pester -Script tests/casa-energia.Tests.ps1"
```

Regras do projeto: lint limpo, testes verdes e nenhum arquivo Python acima de 350 linhas. O CI roda tudo isso em Python 3.10, 3.11, 3.12 e 3.13.

## Problemas comuns

| Sintoma | Causa | Correção |
| --- | --- | --- |
| `numpy` falha ao instalar | Python 3.14+ | Reinstale com 3.10–3.13; os scripts `usar-python-313.ps1` e `remover-python-315.ps1` ajustam o PATH |
| `jarvis` não encontrado | OpenJarvis não instalado no WSL | Instale no Ubuntu; `scripts/jarvis.ps1` chama o binário de lá |
| Saúde do servidor não responde | Servidor fora do ar | Abra `http://127.0.0.1:8000/health`; se não responder, rode `iniciar.ps1` |
| Ollama não responde | Serviço parado | `ollama serve` no Ubuntu, ou `iniciar.ps1` |
| Docker não está no PATH | Docker Desktop não instalado/aberto | Instale ou abra; sem ele, o Home Assistant é ignorado |
| Teste do `avaliar-modelos` falha ao importar | Python 3.12+ com o teste antigo | Atualize o repositório (o teste usa `importlib.util`) |

## Segurança

- Nenhum segredo no repositório: chaves ficam em variáveis de ambiente ou arquivos fora dele (`.env` é ignorado).
- O servidor escuta só em `127.0.0.1` e o analytics fica desligado.
- Ações com efeito externo (enviar, apagar, pagar) pedem confirmação.
