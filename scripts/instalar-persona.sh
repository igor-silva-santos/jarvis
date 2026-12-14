#!/usr/bin/env bash
# Copia jarvis-pt.md para a pasta de personas do OpenJarvis (WSL).
set -e
SRC="${1:?Informe o caminho WSL do arquivo jarvis-pt.md}"
if [ ! -f "$SRC" ]; then
  echo "Arquivo não encontrado no WSL: $SRC" >&2
  exit 1
fi

DEST=""
for d in \
  "$HOME/.openjarvis/src/configs/openjarvis/prompts/personas" \
  "$HOME/OpenJarvis/configs/openjarvis/prompts/personas" \
  "$HOME/.local/share/OpenJarvis/configs/openjarvis/prompts/personas"
do
  if [ -d "$d" ]; then
    DEST="$d"
    break
  fi
done

if [ -z "$DEST" ]; then
  DEST="$(find "$HOME" -type d -path '*/configs/openjarvis/prompts/personas' 2>/dev/null | head -n 1)"
fi

if [ -z "$DEST" ]; then
  DEST="$HOME/.openjarvis/src/configs/openjarvis/prompts/personas"
  mkdir -p "$DEST"
  echo "Pasta criada (OpenJarvis ainda não tinha personas): $DEST"
fi

cp "$SRC" "$DEST/jarvis-pt.md"
echo "Persona instalada em: $DEST/jarvis-pt.md"

JARVIS_BIN="${JARVIS_BIN:-$HOME/.local/bin/jarvis}"
if [ -x "$JARVIS_BIN" ]; then
  echo ""
  echo "Config do OpenJarvis:"
  "$JARVIS_BIN" config path 2>/dev/null || true
  echo "No digest, use: persona = 'jarvis-pt'"
fi
