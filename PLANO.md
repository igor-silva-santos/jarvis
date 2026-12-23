# Plano — JARVIS Pessoal

Versão 3, fechada. Uma fase por vez. Só avance quando o «Pronto quando» passar de verdade.

## Fase 0 — Preparar o projeto

- [x] Repositório `jarvis-casa` criado com `git init` (você roda o comando)
- [x] Estrutura: `docs/`, `config/`, `personas/`, `voice/`, `clap/`, `scripts/`, `tests/`
- [x] `docs/GUIA-JARVIS.md` salvo
- [x] `.gitignore` com `.env` e `*.wav`
- [x] `.cursor/rules/jarvis.mdc` salvo
- [x] `PLANO.md` existe

Pronto quando: repositório criado, estrutura e regras salvas, `PLANO.md` existe.

## Fase 1 — Qualidade de código

- [x] ruff (lint e formatação)
- [x] pytest
- [x] Teto de 350 linhas por arquivo
- [x] Medição sem corrigir, contagem por regra, ordem de correção proposta

Pronto quando: lint sem erros, testes verdes e nenhum arquivo acima de 350 linhas (ou exceções listadas e justificadas).

## Fase 2 — Instalar o OpenJarvis no Windows

- [x] Python 3.10–3.13 e git conferidos
- [x] `install.ps1` baixado, lido e resumido antes de executar
- [x] Instalação no Ubuntu (WSL2), depois que o instalador nativo falhou duas vezes no Rust
- [x] `scripts/jarvis.ps1` aponta para o JARVIS do Ubuntu
- [x] `--version` responde `1.0.5.dev141+gaec6054` e `http://127.0.0.1:8000/health` mostra `{"status":"ok"}`

Pronto quando: `--version` responde e `/health` abre.

## Fase 3 — Cérebro: Ollama, modelo e configuração segura

- [x] Ollama instalado no Ubuntu
- [x] Modelos medidos: `qwen3.5:4b` e `qwen3.5:2b`; `gemma4:e2b` não foi baixado
- [x] `scripts/avaliar-modelos.py` criado e rodado
- [x] Modelo escolhido: `qwen3.5:4b`
- [x] Backup e preset `morning-digest-minimal --force`
- [x] `config.toml`: Ollama, modelo 4B, analytics desligado, servidor em `127.0.0.1`
- [x] `doctor`, `scan`, `scan --data-boundaries` e `ask` em português

Pronto quando: o modelo escolhido responde em português correto, a velocidade está anotada, o `config.toml` aponta para ele com analytics desligado e servidor em `127.0.0.1`, e o doctor não mostra erro de motor.

## Fase 4 — Conectar as fontes

Adiada a pedido. O cérebro já conversa sem Gmail, Agenda e Tarefas. E-mail, agenda, clima e notícias entram quando houver tempo. Nada desta fase está concluído.

- [ ] Projeto Google Cloud, APIs e credencial de app para computador
- [ ] Troca temporária de escopos para somente leitura, conexão e reversão
- [ ] Permissões conferidas em myaccount.google.com/permissions
- [x] voice/clima.py: consulta de clima falado via Open-Meteo, sem chave
- [ ] Voce validou clima e pergunta combinada de hora + clima no loop
- [ ] Fonte de clima configurada no briefing do OpenJarvis
- [ ] Feeds RSS testados e aprovados
- [ ] `connect --list` confere as conexões

Pronto quando: o Google aparece conectado com permissões de leitura, o clima e os feeds respondem e nenhuma credencial está no repositório.

## Fase 5 — Briefing matinal em português

- [x] `personas/jarvis-pt.md` e `scripts/instalar-persona.ps1` (instale no OpenJarvis com o script)
- [ ] Estágio A: Gmail e Agenda
- [ ] Briefing em texto conferido com a realidade
- [ ] Estágio B: clima e notícias

Pronto quando: o briefing em texto sai em português, correto e sem invenções, na ordem da persona, com e sem a seção world.

## Fase 6 — Ouvidos e voz em português

- [x] Ambiente `.venv` no Python 3.12 e dependências (Kokoro 0.9.4)
- [x] `voice/dispositivos.py`, `voice/ouvir.py`, `voice/falar.py` e `config/audio.yaml`
- [x] Teste inicial de fala (Kokoro toca; qualidade aceita como provisória)
- [ ] Escuta 9 de 10 em menos de 3 s e voz definitiva (melhor TTS local depois)

Voz: ficamos com `pm_santa`, velocidade 0,92, até escolher alternativa melhor (sem nuvem).

Pronto quando: a voz toca o briefing de teste inteiro sem travar, a escuta acerta 9 de 10 frases em menos de 3 segundos e o áudio não sai do computador.

## Fase 7 — Escuta contínua e «Bom dia»

- [x] `voice/escutar.py`, `voice/conversa.py` e `scripts/escutar.ps1`
- [x] Apertar Enter para falar (escuta contínua e palmas ficam para depois)
- [x] «Bom dia» lê cache `briefing-AAAA-MM-DD.txt` ou gera digest (180 s)
- [x] Pergunta via `127.0.0.1:8000`, fallback Ollama; aviso após 2 s
- [x] Testes unitários (áudio mockado)
- [ ] Você validou: bom dia, pergunta simples e 9/10 transcrições em menos de 3 s

Pronto quando: dizer «bom dia» toca o briefing completo, uma pergunta simples recebe resposta falada e a transcrição leva menos de 3 segundos em 9 de 10 tentativas.

## Fase 8 — As duas palmas

- [ ] `clap/palmas.py` e `config/palmas.yaml`
- [ ] Amostras gravadas na sala
- [ ] `scripts/instalar-palmas.ps1` no login

Pronto quando: 9 de 10 pares de palmas acordam o assistente, há no máximo 1 falso positivo por hora com TV ou música, e o listener sobe sozinho no login.

## Fase 9 — Interface no navegador e revisão

- [ ] `jarvis gui` abre
- [ ] `scripts/check-casa.py` mostra OK

Pronto quando: a interface abre e o doctor oficial, o scan e o `check-casa.py` mostram tudo OK.

## Fase 10 — Rodar todo dia

- [ ] `scripts/gerar-briefing.ps1`
- [ ] `scripts/agendar-briefing.ps1` (sugestão: 06:30)
- [ ] Tarefa testada
- [ ] Serviço do OpenJarvis (opcional)

Pronto quando: na manhã seguinte o arquivo de hoje existe sem você ter pedido e toca ao comando de voz.

## Fase 11 — Casa pelo Home Assistant

O assistente pessoal continua no jarvis-casa. O Home Assistant só recebe comando de luz, tomada, TV, ar e leitura de sensor. Ações críticas pedem «confirmo».

- [x] `config/casa.yaml` sem token
- [x] Cliente local em `voice/casa.py` e intenção em `voice/intencao_casa.py`
- [x] Loop de voz desvia comando de casa, sem passar pelo Ollama
- [x] `scripts/checar-casa.ps1` e testes
- [ ] Você criou o token e `checar-casa.ps1` mostrou OK
- [ ] «liga a luz da sala» funcionou no loop de voz

Pronto quando: um comando simples de casa é falado de volta com o que o Home Assistant respondeu, e uma pergunta comum continua no OpenJarvis.

## Extra — Nuvem gratuita com Ollama de reserva

Pedido seu, antes do núcleo fechar. A conversa comum pode ir à nuvem gratuita. Briefing, casa e revisão da transcrição continuam locais. O Ollama entra quando a nuvem falha, a cota acaba ou a internet cai.

- [x] Conversa tenta a nuvem só com `usar_nuvem: true` e chave no ambiente
- [x] Segredos riscados antes do texto sair
- [x] Se a nuvem falhar, segue OpenJarvis e depois Ollama (`qwen3.5:4b`, depois `qwen3.5:2b`)
- [ ] Você gravou a chave no ambiente e ligou `usar_nuvem: true`
- [ ] Você validou: pergunta comum pela nuvem e a mesma pergunta com a internet ou a chave desligada, respondida pelo Ollama

Pronto quando: uma pergunta comum volta pela nuvem, uma falha da nuvem cai no Ollama, e nenhuma chave está no repositório.

## Checklist final

- [ ] Duas palmas acordam o assistente e ele diz «Online. Às suas ordens.»
- [ ] «Bom dia» toca o briefing completo, em português e com dados corretos
- [ ] Escuta e fala em português, localmente
- [ ] Comando de casa passa pelo Home Assistant, com token fora do repositório
- [ ] O briefing é gerado sozinho todo dia e fica guardado
- [ ] O Google está conectado só com permissão de leitura
- [ ] `jarvis doctor`, `jarvis scan` e `check-casa.py` mostram tudo OK
- [ ] Lint, testes e limite de 350 linhas passando
- [ ] Nenhuma chave de nuvem no ambiente e analytics desligado
- [ ] Backup da pasta `.openjarvis` feito e guardado com segurança
- [ ] README do jarvis-casa com instalar, rodar e corrigir problemas
