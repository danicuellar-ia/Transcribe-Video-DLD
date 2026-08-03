---
name: transcribir-video
description: Transcribe y traduce al español un video (archivo local o link de Instagram, TikTok, X/Twitter, Facebook o YouTube), entregando el texto directamente en el chat. Usar cuando el usuario pida "transcribe este video", "tradúcelo al español", pase un link de esas plataformas, o pida identificar hook/cuerpo/CTA de un video.
---

# Transcribir y traducir video

Transcribe/traduce y **entrega el resultado directamente en el chat**, sin guardar archivos en el proyecto actual.

## Paso 1: verificar dependencias (solo la primera vez)
Si falla por dependencias faltantes, instalar:
```
brew install ffmpeg yt-dlp
pip3 install -U openai-whisper certifi
# Opcional, para separación de voces:
pip3 install -U pyannote.audio
```
Diarización (separación de voces) es opcional y requiere además un `HF_TOKEN` de Hugging Face en el entorno (`export HF_TOKEN=hf_...`), con acceso aceptado a `pyannote/speaker-diarization-3.1`, `pyannote/segmentation-3.0` y `pyannote/speaker-diarization-community-1`. Sin token, el plugin transcribe/traduce igual, solo sin separar voces.

## Paso 2: ejecutar
Una sola llamada bloqueante (nunca hacer polling — toma ~10-30s para clips cortos):

```
"${CLAUDE_PLUGIN_ROOT}/scripts/transcribir-global.sh" <archivo.mp4 | url>
```

Esto:
- Si es URL: descarga solo el audio (yt-dlp), a un directorio temporal.
- Transcribe con Whisper modelo `small`, forzado a CPU (`--device mps` rompe con logits NaN/inf, bug conocido de `openai-whisper` en Apple Silicon).
- Si hay `HF_TOKEN` y `pyannote.audio` instalado, corre diarización automáticamente.
- Imprime el texto resultante en stdout. Texto plano si 1 voz; si detecta 2+, empieza con `Voces detectadas: N` y cada línea etiquetada `Voz 1:`/`Voz 2:`.
- Borra todo lo temporal al terminar (no persiste nada en disco).

## Paso 3: traducir y entregar en el chat
Con el texto obtenido, traducir siguiendo estas reglas:
- Tono **tú**, nunca "usted".
- Traducción natural y fluida, no literal palabra por palabra.
- No inventar datos ni omitir información.
- Nombres propios (marcas, personas, productos) se mantienen como aparecen — no corregir ni sustituir por suposiciones.
- Estructurar en bloques **HOOK** (gancho inicial, corto) / **CUERPO** / **CTA** (cierre — llamado a la acción, no un resumen).
- Si el texto tiene `Voces detectadas: N` (N≥2), conservar las etiquetas `Voz 1:`/`Voz 2:` en la traducción.
- Agregar al final `URL: <la url original>` (o `(archivo local, sin URL)` si no era una URL).

**No guardar en archivos** — entregar todo directamente como respuesta en el chat.

## Límite conocido: separación de voces
La detección automática de voces (pyannote) **no es confiable** con turnos muy cortos (~1s, formato pregunta/respuesta rápido) ni con voces tonalmente parecidas — puede fusionar 2 voces en 1, o fallar la alternancia real. Si el video parece tener más voces de las detectadas (video corto + pocos cambios detectados vs. muchas frases cortas), preguntar al usuario antes de asumir que el resultado es correcto. No inventar una alternancia (ej. "impares/pares") sin que el usuario la confirme explícitamente línea por línea.
