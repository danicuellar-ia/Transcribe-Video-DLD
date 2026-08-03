#!/usr/bin/env python3
"""
Combina la transcripción de Whisper (JSON con segmentos+timestamps) con la
diarización de pyannote.audio (quién habla en qué momento) y escribe el
resultado directamente en el archivo <salida.txt> (normalmente el
_original.txt del video): texto plano si solo hay 1 voz, o etiquetado
"Voz 1: ...", "Voz 2: ...", etc. si hay 2 o más.

Uso: python3 diarizar.py <audio.mp3> <whisper.json> <salida.txt>
Requiere HF_TOKEN en variable de entorno (ver .env).

NOTA IMPORTANTE: el conteo automático de hablantes de pyannote es poco
confiable con voces cortas o tonalmente parecidas (puede fusionar 2 voces
en 1, o dividir 1 sola voz en 2). Se probó un heurístico de similitud de
embeddings para corregirlo automáticamente y NO funcionó: en las pruebas,
la similitud fue más alta entre 2 voces realmente distintas (0.958) que
entre una misma voz dividida por error (0.93) — el patrón fue inverso al
esperado. No hay un umbral confiable con tan poca señal, así que no se
intenta corregir solo. Si el usuario indica que el conteo detectado está
mal, volver a correr forzando MIN_SPEAKERS=<n> (ver GUIA_TRADUCCION.md).
"""
import sys
import json
import os
import subprocess
import tempfile

def main():
    if len(sys.argv) != 4:
        print("Uso: diarizar.py <audio> <whisper.json> <salida.txt>")
        sys.exit(1)

    audio_path, json_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]

    hf_token = os.environ.get("HF_TOKEN")
    if not hf_token:
        print("ERROR: falta HF_TOKEN en el entorno.")
        sys.exit(1)

    from pyannote.audio import Pipeline

    # pyannote calcula duraciones de forma imprecisa con MP3 (padding del
    # encoder), lo que rompe el recorte por chunks. Se convierte a WAV mono
    # 16kHz (formato que espera el modelo) antes de diarizar.
    wav_path = audio_path
    tmp_wav = None
    if not audio_path.lower().endswith(".wav"):
        tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_wav.close()
        subprocess.run(
            ["ffmpeg", "-y", "-i", audio_path, "-ac", "1", "-ar", "16000", tmp_wav.name],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        wav_path = tmp_wav.name

    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1", token=hf_token
    )

    kwargs = {"max_speakers": int(os.environ.get("MAX_SPEAKERS", "10"))}
    if "MIN_SPEAKERS" in os.environ:
        kwargs["min_speakers"] = int(os.environ["MIN_SPEAKERS"])

    diarization = pipeline(wav_path, **kwargs)

    if tmp_wav:
        os.unlink(tmp_wav.name)

    # pyannote.audio >= 4.0 devuelve un DiarizeOutput con .speaker_diarization
    annotation = getattr(diarization, "speaker_diarization", diarization)
    turns = [(turn.start, turn.end, speaker)
             for turn, _, speaker in annotation.itertracks(yield_label=True)]

    speakers = sorted(set(s for _, _, s in turns))
    speaker_map = {s: f"Voz {i+1}" for i, s in enumerate(speakers)}

    def speaker_at(t):
        for start, end, spk in turns:
            if start <= t <= end:
                return speaker_map[spk]
        if turns:
            closest = min(turns, key=lambda tr: min(abs(tr[0]-t), abs(tr[1]-t)))
            return speaker_map[closest[2]]
        return "Voz 1"

    with open(json_path) as f:
        whisper_data = json.load(f)

    segments = whisper_data["segments"]

    lines = []
    current_speaker = None
    current_text = []

    for seg in segments:
        mid = (seg["start"] + seg["end"]) / 2
        spk = speaker_at(mid)
        if spk != current_speaker:
            if current_text:
                lines.append(f"{current_speaker}: {' '.join(current_text).strip()}")
            current_speaker = spk
            current_text = [seg["text"].strip()]
        else:
            current_text.append(seg["text"].strip())

    if current_text:
        lines.append(f"{current_speaker}: {' '.join(current_text).strip()}")

    with open(out_path, "w") as f:
        if len(speakers) >= 2:
            f.write(f"Voces detectadas: {len(speakers)}\n\n")
            f.write("\n\n".join(lines))
        else:
            f.write(whisper_data["text"].strip())
        f.write("\n")

    print(f"Voces detectadas: {len(speakers)}")
    print(f"Guardado en: {out_path}")

if __name__ == "__main__":
    main()
