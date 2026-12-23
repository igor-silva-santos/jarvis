# Voz clonada no JARVIS

O Kokoro continua sendo o motor padrão: rápido, local e estável no loop de voz. A clonagem entra como opção, com o **XTTS-v2** (pacote `coqui-tts`), em português (`clone_idioma: pt`). O texto e o WAV da sua voz **não saem do computador**. A primeira execução baixa o modelo (~1,8 GB) para o cache local; depois disso a síntese é offline.

A GTX 1050 de 2 GB não segura o XTTS com folga. O padrão é `clone_dispositivo: cpu`. Os 16 GB de RAM cabem o modelo (~3 a 4,5 GB) junto com o Whisper, mas feche programas pesados na primeira carga.

## Por que este motor

| Opção | Português do Brasil | CPU nesta máquina | Latência no loop | Instalação no Windows / Python 3.12 |
| --- | --- | --- | --- | --- |
| **XTTS-v2 (`coqui-tts`)** | Sim, zero-shot com um WAV | Sim | Lento: vários segundos por frase | Média; use o fork `coqui-tts`, não o `TTS` antigo |
| F5-TTS pt-BR | Sim, com modelo da comunidade | Sim, porém bem mais lento | Inviável no diálogo (~2 min por frase em relatos de CPU) | Pesada (ffmpeg + checkpoint à parte) |
| Chatterbox Multilingual | Sim | Sim | ~20 s por frase em CPU fraca | Projeto arquivado em 2026 |
| OpenVoice v2 | Sem TTS nativo em português | Sim | A conversão é rápida, o sotaque não é pt-BR | Frágil no Windows |
| Piper + RVC | Piper fala pt-BR; RVC exige treino | Piper é rápido | Bom depois de treinar a sua voz | Duas pilhas e treino, não é zero-shot |

O XTTS troca velocidade por semelhança com a sua voz. No loop, espere **cerca de 8 a 20 s** até o primeiro áudio de uma frase curta no Ryzen 7 5700X, e mais no briefing longo. A licença dos pesos XTTS é **não comercial** (uso pessoal do JARVIS cabe).

## 1. Instalar

No `.venv` do jarvis-casa (Python 3.12):

```
powershell -ExecutionPolicy Bypass -Command "Set-Location 'E:\Dados\Documents\gitlab-igordasilvasantos38\JARVIS\jarvis-casa'; .\.venv\Scripts\python.exe -m pip install torchaudio torchcodec coqui-tts"
```

Se o Kokoro ainda não tiver puxado o PyTorch:

```
powershell -ExecutionPolicy Bypass -Command "Set-Location 'E:\Dados\Documents\gitlab-igordasilvasantos38\JARVIS\jarvis-casa'; .\.venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu"
```

Não instale o pacote antigo `TTS` (`coqui-ai/TTS`): ele recusa Python 3.12.

O `torchaudio` atual abre áudio pelo TorchCodec, que no Windows pede o FFmpeg **full-shared** (com DLLs). O build estático (`full_build`) não serve. O JARVIS lê a amostra `.wav` pelo `soundfile`, então o clone não depende dessas DLLs.

## 2. Gravar a amostra

Sala quieta, microfone já escolhido em `config/audio.yaml`, uns 30 segundos, um só falante, sem música.

```
powershell -ExecutionPolicy Bypass -File scripts\gravar-amostra-voz.ps1
```

O arquivo vai para `%LOCALAPPDATA%\jarvis-casa\voz\amostra.wav` (fora do repositório). `*.wav` já está no `.gitignore`. Outro destino: variável `JARVIS_VOZ_AMOSTRA` ou a chave `amostra_voz`.

Leia o texto que o script mostra, no tom do dia a dia, perto do microfone. Evite saturação e eco.

O XTTS copia o ambiente da amostra: sala com eco, volume baixo ou áudio de vídeo comprimido saem sussurrados, graves e com reverberação. Antes de clonar, o JARVIS gera `amostra_xtts.wav` ao lado da amostra (FFmpeg, se estiver no PATH; senão só normaliza). A velocidade do clone é `clone_velocidade: 1.0`, independente do Kokoro.

## 3. Ligar o motor

Em `config/audio.yaml`:

```
motor: clone
amostra_voz: C:\Users\Igor\AppData\Local\jarvis-casa\voz\amostra.wav
clone_idioma: pt
clone_dispositivo: cpu
```

Teste uma frase:

```
powershell -ExecutionPolicy Bypass -Command "Set-Location 'E:\Dados\Documents\gitlab-igordasilvasantos38\JARVIS\jarvis-casa'; .\.venv\Scripts\python.exe -m voice.falar --clone Bom dia, senhor."
```

Para voltar ao Kokoro: `motor: kokoro`.

Se o clone falhar (pacote ausente, WAV sumido, modelo), o `falar.py` cai no Kokoro e, se este também falhar, na voz do Windows.

## 4. Testes

```
powershell -ExecutionPolicy Bypass -Command "Set-Location 'E:\Dados\Documents\gitlab-igordasilvasantos38\JARVIS\jarvis-casa'; .\.venv\Scripts\python.exe -m pytest -q tests\test_voz_clonada.py tests\test_gravar_amostra.py tests\test_falar_clone.py tests\test_config_audio.py tests\test_falar.py"
```

## Limites

- Não é tempo real. O Kokoro segue melhor para pergunta e resposta rápidas.
- Números e siglas ainda soam melhor por extenso, como a persona já pede.
- A clonagem copia o timbre da amostra: grave você mesmo; não use voz de outra pessoa sem autorização.
- `clone_dispositivo: cuda` só vale se um dia a placa tiver VRAM de sobra. Nesta GTX 1050, deixe `cpu`.
