# Casa no JARVIS

O jarvis-casa continua sendo o assistente pessoal: escuta, voz Kokoro, «bom dia» e conversa com o OpenJarvis. O Home Assistant entra só como o braço da casa.

```
Enter / palmas -> jarvis-casa (escuta)
  -> «bom dia» -> briefing do OpenJarvis
  -> luz, tomada, temperatura -> Home Assistant
  -> o resto -> OpenJarvis / Ollama
  -> jarvis-casa (voz Kokoro)
```

Porta, fechadura, portão, garagem e alarme pedem «confirmo» antes de agir. «para» ou «não» desistem.

## O que você precisa ter

- Home Assistant em `http://127.0.0.1:8123`, ou outro endereço em `config/casa.yaml`
- Um token de longa duração, só na variável `JARVIS_HA_TOKEN`
- Entidades com nomes simples e Área, expostas ao Assist

O token não entra no repositório. O Ollama continua em `127.0.0.1`.

## Ligar o token nesta sessão

No Home Assistant: perfil, Segurança, Tokens de acesso de longa duração. Crie um e cole só no ambiente, nunca no chat nem no yaml.

```
powershell -ExecutionPolicy Bypass -Command "$env:JARVIS_HA_TOKEN = 'cole-o-token-aqui'"
```

Para gravar no usuário do Windows, sem colocar no repositório:

```
powershell -ExecutionPolicy Bypass -Command "[Environment]::SetEnvironmentVariable('JARVIS_HA_TOKEN', 'cole-o-token-aqui', 'User')"
```

Feche e abra o terminal depois disso.

## Conferir

```
powershell -ExecutionPolicy Bypass -File scripts\checar-casa.ps1
```

## Testar o loop

```
powershell -ExecutionPolicy Bypass -File scripts\escutar.ps1
```

Diga «liga a luz da sala» e depois «qual a temperatura do quarto». Frases como «que horas são» e «bom dia» seguem o caminho antigo.

## Testes

```
python -m pytest -q tests/test_intencao_casa.py tests/test_config_casa.py tests/test_casa.py tests/test_casa_fala.py tests/test_escutar_casa.py tests/test_escutar.py
powershell -ExecutionPolicy Bypass -Command "Invoke-Pester -Path tests\checar-casa.Tests.ps1"
```
