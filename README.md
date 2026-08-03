# transcribir-video

Plugin de Claude Code que transcribe y traduce al español videos de Instagram, TikTok, X/Twitter, Facebook y YouTube — con separación de voces opcional (diarización).

## Instalación

```
claude plugin marketplace add danicuellar-ia/Transcribe-Video-DLD
claude plugin install transcribir-video@danicuellar-ia
```

## Requisitos

- [ffmpeg](https://ffmpeg.org/) y [yt-dlp](https://github.com/yt-dlp/yt-dlp) (`brew install ffmpeg yt-dlp` en macOS)
- Python 3 con `openai-whisper` y `certifi` (`pip3 install openai-whisper certifi`)
- Opcional, para separar voces: `pyannote.audio` (`pip3 install pyannote.audio`) y un token de [Hugging Face](https://huggingface.co/settings/tokens) con acceso aceptado a:
  - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
  - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
  - [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)

  Exporta el token antes de usar el plugin: `export HF_TOKEN=hf_...`

## Uso

Dentro de cualquier conversación de Claude Code, con el plugin instalado:

```
Transcribe este video: https://www.instagram.com/reel/XXXX/
```

El plugin descarga solo el audio (nunca el video completo), transcribe con Whisper, opcionalmente separa voces, y Claude traduce el resultado directamente en el chat — sin guardar archivos.

## Licencia

MIT
