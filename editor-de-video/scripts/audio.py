#!/usr/bin/env python3
"""Áudio da voz: extrai do bruto, trata e corta nos MESMOS segmentos do vídeo.

Uso:
  uv run -q --with numpy --with soundfile python audio.py BRUTO.mp4 --dir trabalho [--sem-tratamento]

Gera trabalho/voz.wav (48 kHz, mono) já cortado, com:
- fade-in de 8 ms e fade-out de 25 ms SÓ onde existe corte de verdade (trechos contínuos emendam sem fade)
  -> sem estalo, sem "glitch" nem sílaba engolida no fim da palavra;
- cadeia de voz: passa-alta 75 Hz, tira um pouco de "lama" em 200 Hz, presença em 3,5 kHz,
  compressor suave e limitador. Loudness final (-14 LUFS) é feito só na exportação.
"""
import argparse, json, subprocess, tempfile
from pathlib import Path
import numpy as np, soundfile as sf

CADEIA = ("highpass=f=75,afftdn=nf=-25,equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=1.5,"
          "acompressor=threshold=-22dB:ratio=3:attack=5:release=100:makeup=3,alimiter=limit=0.95")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("--dir", required=True)
    p.add_argument("--sem-tratamento", action="store_true", help="não aplica EQ/compressor/redução de ruído")
    a = p.parse_args()
    d = Path(a.dir)
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / "bruto.wav"
        af = ["-af", CADEIA] if not a.sem_tratamento else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "48000", *af,
                        "-c:a", "pcm_f32le", str(bruto)], check=True)
        x, sr = sf.read(str(bruto))
    segs = json.loads((d / "segmentos.json").read_text(encoding="utf-8"))
    FI, FO = int(0.008 * sr), int(0.025 * sr)
    parts = []
    for k, (s, e) in enumerate(segs):
        n = int(round((e - s) * sr))
        y = x[int(round(s * sr)): int(round(s * sr)) + n].copy()
        y = np.pad(y, (0, max(0, n - len(y))))[:n]
        cont_ant = k > 0 and abs(segs[k - 1][1] - s) < 1e-6
        cont_prox = k + 1 < len(segs) and abs(segs[k + 1][0] - e) < 1e-6
        if not cont_ant: y[:FI] *= np.linspace(0, 1, FI)
        if not cont_prox: y[-FO:] *= np.cos(np.linspace(0, np.pi / 2, FO)) ** 2
        parts.append(y)
    y = np.concatenate(parts)
    sf.write(str(d / "voz.wav"), y, sr, subtype="PCM_16")
    print(f"voz.wav: {len(y)/sr:.2f}s ({len(segs)} segmentos)")


if __name__ == "__main__":
    main()
