#!/bin/bash
# Transcribe (y opcionalmente diariza) un video desde CUALQUIER directorio,
# sin guardar nada en el proyecto donde se invoca. Imprime el texto
# resultante en stdout — todo lo demás es temporal y se borra al terminar.
#
# Uso: transcribir-global.sh <archivo.mp4 | url>
#
# Requiere: ffmpeg, yt-dlp, openai-whisper, certifi (pip). Diarización
# (separación de voces) es opcional: requiere pyannote.audio y un
# HF_TOKEN en el entorno (export HF_TOKEN=hf_... antes de correr, o un
# archivo .env en el directorio actual con esa línea).

set -e

INPUT="$1"
if [ -z "$INPUT" ]; then
  echo "Uso: $0 <archivo.mp4 | url>" >&2
  exit 1
fi

# CLAUDE_PLUGIN_ROOT lo define Claude Code al correr un plugin. Si se
# ejecuta fuera de un plugin (standalone), cae al directorio del script.
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
SCRIPT_DIR="$PLUGIN_ROOT/scripts"

command -v ffmpeg >/dev/null 2>&1 || { echo "ERROR: falta ffmpeg (brew install ffmpeg)" >&2; exit 1; }
command -v yt-dlp >/dev/null 2>&1 || { echo "ERROR: falta yt-dlp (brew install yt-dlp)" >&2; exit 1; }
python3 -c "import whisper" >/dev/null 2>&1 || { echo "ERROR: falta openai-whisper (pip3 install openai-whisper)" >&2; exit 1; }

export SSL_CERT_FILE=$(python3 -c "import certifi; print(certifi.where())" 2>/dev/null || echo "")
if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

WORKDIR=$(mktemp -d)
trap 'rm -rf "$WORKDIR"' EXIT

if [[ "$INPUT" == http* ]]; then
  yt-dlp -q -x --audio-format mp3 -o "$WORKDIR/audio.%(ext)s" "$INPUT" >&2
  AUDIO="$WORKDIR/audio.mp3"
else
  AUDIO="$INPUT"
fi

# NOTA: --device mps produce logits NaN/inf en openai-whisper (bug conocido
# en Apple Silicon). Se fuerza CPU a propósito.
echo "Transcribiendo $AUDIO (device=cpu) ..." >&2
python3 -m whisper "$AUDIO" --task transcribe --model small --device cpu \
  --output_format json --output_dir "$WORKDIR" --verbose False \
  2> >(grep -v "FP16 is not supported" >&2)

JSON="$WORKDIR/$(basename "${AUDIO%.*}").json"
OUT="$WORKDIR/out.txt"

DIARIZED=false
if [ -n "$HF_TOKEN" ] && python3 -c "import pyannote.audio" >/dev/null 2>&1; then
  echo "Detectando hablantes ..." >&2
  if python3 "$SCRIPT_DIR/diarizar.py" "$AUDIO" "$JSON" "$OUT" \
    2> >(grep -vE "std\(\): degrees of freedom|std = sequences\.std" >&2); then
    DIARIZED=true
  fi
fi

if [ "$DIARIZED" = false ]; then
  python3 -c "
import json
with open('$JSON') as f:
    d = json.load(f)
print(d['text'].strip())
" > "$OUT"
fi

cat "$OUT"
