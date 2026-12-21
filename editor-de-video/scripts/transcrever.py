#!/usr/bin/env python3
"""Transcreve o vídeo BRUTO com tempo por palavra (Whisper local, grátis).

Uso:
  uv run -q --with faster-whisper python transcrever.py BRUTO.mp4 --dir trabalho [--lang pt] [--modelo small]

Gera em --dir:
  audio16k.wav      áudio mono 16 kHz (usado também pela detecção de silêncio)
  words.json        [{"text","start","end"}] — tempo de cada palavra no bruto
  transcricao.txt   uma frase por linha com [início-fim] — é o que o Claude lê para escolher os takes
"""
import argparse, json, subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("--dir", required=True)
    p.add_argument("--lang", default="pt")
    p.add_argument("--modelo", default="mobiuslabsgmbh/faster-whisper-large-v3-turbo")
    a = p.parse_args()
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    wav = d / "audio16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)

    from faster_whisper import WhisperModel
    try:
        m = WhisperModel(a.modelo, device="cpu", compute_type="int8")
    except Exception as e:
        print(f"(modelo {a.modelo} indisponível: {e}; usando 'small')")
        m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(wav), language=a.lang, word_timestamps=True, vad_filter=False,
                           beam_size=5, condition_on_previous_text=False)
    words, lines = [], []
    for s in segs:
        ws = [w for w in (s.words or []) if w.word.strip()]
        words += [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for w in ws]
        if ws:
            lines.append(f"[{ws[0].start:7.2f} - {ws[-1].end:7.2f}] {s.text.strip()}")
    (d / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "transcricao.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(words)} palavras, {len(lines)} frases -> {d/'transcricao.txt'}\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
