#!/usr/bin/env bash
# Ollama agora sobe no Windows, na placa de vídeo.
# Este script só existe se alguém ainda quiser o servidor antigo do Ubuntu.
set -euo pipefail

if command -v ollama >/dev/null 2>&1; then
  if ! pgrep -x ollama >/dev/null 2>&1; then
    nohup ollama serve >/tmp/ollama-casa.log 2>&1 &
    sleep 2
  fi
fi

BINARIO="/home/igor/.openjarvis/.venv/bin/jarvis"
if [ -x "$BINARIO" ]; then
  if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
    "$BINARIO" start --host 127.0.0.1 --port 8000
  fi
else
  echo "jarvis nao encontrado em $BINARIO" >>/home/igor/.openjarvis/server.log
fi
