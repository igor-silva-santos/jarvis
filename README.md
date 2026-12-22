# jarvis-casa

O corpo do JARVIS pessoal: ouvidos, voz, duas palmas e o loop de voz em português.

O cérebro é o [OpenJarvis](https://github.com/SWE-agent/OpenJarvis) rodando localmente (modelo no Ollama, servidor só em `127.0.0.1`). O `jarvis-casa` cuida do que o OpenJarvis ainda não faz bem: escuta, fala, ativação por palmas e o pedido «bom dia». Os dois conversam só por HTTP local ou linha de comando.

```
duas palmas -> jarvis-casa (escuta)
  -> bom dia: OpenJarvis (briefing)
  -> luz, tomada, temperatura: Home Assistant
  -> o resto: nuvem gratuita (se você ligar) -> OpenJarvis / Ollama
  -> jarvis-casa (voz) -> alto-falante
```

A casa entra pelo Home Assistant. O token fica só em `JARVIS_HA_TOKEN`. Detalhes em `docs/CASA.md`.

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `voice/` | Ouvidos e voz: transcrição (faster-whisper), fala (Kokoro), dispositivos de áudio, conversa local, persona e respostas rápidas |
| `scripts/` | PowerShell (casa, atalhos, áudio, persona) e Python (medição de modelos, checagem de linhas) |
| `tests/` | Testes do pytest e do Pester (`*.Tests.ps1`) |
| `docs/` | Guia completo (`GUIA-JARVIS.md`), casa (`CASA.md`) e o diagnóstico do JARVIS (`JARVIS-ANTES-DEPOIS.md`) |
| `config/` | `audio.yaml`, `cerebro.yaml`, `casa.yaml` (Home Assistant, sem token) e `caminhos.md` |
| `personas/` | Persona do JARVIS em português (`jarvis-pt.md`) |
| `clap/` | Detecção das duas palmas (fase futura) |
| `PLANO.md` | Plano por fases, com o «Pronto quando» de cada uma |

## Requisitos

- Windows 10 1809+ com PowerShell 5.1+
- Python 3.10 a 3.13 (o 3.14+ ainda não tem pacotes numpy para Windows)
- git no PATH
- Pester 5.9.2 para os testes PowerShell: `Install-Module Pester -RequiredVersion 5.9.2`
- Microfone e alto-falante para o loop de voz
- Opcional: WSL2 com Ubuntu (onde o OpenJarvis é instalado), Ollama e Docker (Home Assistant)

## Instalar

```
git clone https://github.com/igor-silva-santos/jarvis.git
cd jarvis
python -m venv .venv
.venv\Scripts\python -m pip install pytest ruff numpy
```

Para o loop de voz, instale também as dependências de voz no `.venv` (veja `docs/GUIA-JARVIS.md`, Fase 6).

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

Conferir se o Home Assistant responde (precisa de `JARVIS_HA_TOKEN` no ambiente):

```
powershell -ExecutionPolicy Bypass -File scripts\checar-casa.ps1
```

Conferir se o Jarvis e o Ollama respondem:

```
powershell -ExecutionPolicy Bypass -File scripts\checar-cerebro.ps1
```

Comando do OpenJarvis direto do Windows (via Ubuntu):

```
powershell -ExecutionPolicy Bypass -File scripts\jarvis.ps1 doctor
```

Loop de voz (aperte Enter para falar):

```
powershell -ExecutionPolicy Bypass -File scripts\escutar.ps1
```

Escolher microfone e alto-falante (grava em `config/audio.yaml`):

```
powershell -ExecutionPolicy Bypass -File scripts\listar-audio.ps1
powershell -ExecutionPolicy Bypass -File scripts\escolher-microfone.ps1
powershell -ExecutionPolicy Bypass -File scripts\escolher-saida.ps1
```

Instalar a persona no OpenJarvis (WSL):

```
powershell -ExecutionPolicy Bypass -File scripts\instalar-persona.ps1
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
powershell -ExecutionPolicy Bypass -Command "Invoke-Pester -Path tests"
```

Regras do projeto: lint limpo, testes verdes e nenhum arquivo de código acima de 350 linhas. O CI roda o Python em 3.10, 3.11, 3.12 e 3.13 (Linux) e o Pester 5.9.2 no Windows.

## Problemas comuns

| Sintoma | Causa | Correção |
| --- | --- | --- |
| `numpy` falha ao instalar | Python 3.14+ | Reinstale com 3.10–3.13; os scripts `usar-python-313.ps1` e `remover-python-315.ps1` ajustam o PATH |
| `jarvis` não encontrado | OpenJarvis não instalado no WSL | Instale no Ubuntu; `scripts/jarvis.ps1` chama o binário de lá |
| Saúde do servidor não responde | Servidor fora do ar | Abra `http://127.0.0.1:8000/health`; se não responder, rode `iniciar.ps1` |
| Ollama não responde | Serviço parado | `ollama serve` no Ubuntu, ou `iniciar.ps1` |
| Docker não está no PATH | Docker Desktop não instalado/aberto | Instale ou abra; sem ele, o Home Assistant é ignorado |
| O JARVIS não escuta ou escuta o microfone errado | Dispositivo de entrada errado | `scripts\listar-audio.ps1` e `scripts\escolher-microfone.ps1` |
| Voz sai no dispositivo errado | Saída de áudio errada | `scripts\escolher-saida.ps1` |
| Pester: `BeforeAll command may only be used inside a Describe block` | Pester antigo (3.4, embutido no Windows) | Instale o 5.9.2: `Install-Module Pester -RequiredVersion 5.9.2 -Force` |
| Teste do `avaliar-modelos` falha ao importar | Python 3.12+ com o teste antigo | Atualize o repositório (o teste usa `importlib.util`) |

## Segurança

- Nenhum segredo no repositório: chaves ficam em variáveis de ambiente ou arquivos fora dele (`.env` é ignorado).
- O servidor escuta só em `127.0.0.1` e o analytics fica desligado.
- O áudio dos ouvidos e da voz fica na memória do computador: não sai da máquina.
- A conversa comum só vai à nuvem gratuita com `usar_nuvem: true` em `config/cerebro.yaml` e com `NVIDIA_API_KEY` ou `OPENROUTER_API_KEY` no ambiente. Sem isso, o cérebro continua local. Se a nuvem falhar, o Ollama responde.
- Ações com efeito externo (enviar, apagar, pagar) pedem confirmação.
