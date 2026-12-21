#!/usr/bin/env python3
"""Storyboard para revisão ANTES do render final.

Uso:
  python3 storyboard.py --dir trabalho [--video trabalho/base.mp4]

Gera:
  trabalho/storyboard.jpg  um quadro do meio de cada segmento, numerado, em grade
  trabalho/storyboard.md   tabela: nº | tempo na montagem | duração | o que é falado
O Claude mostra os dois para a pessoa e pergunta o que ajustar (tirar/trocar take, mudar ordem, efeitos).
"""
import argparse, json, subprocess, tempfile
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", required=True); p.add_argument("--video")
    p.add_argument("--colunas", type=int, default=6)
    a = p.parse_args()
    d = Path(a.dir)
    video = a.video or str(d / "base.mp4")
    segs = json.loads((d / "segmentos.json").read_text(encoding="utf-8"))
    words = json.loads((d / "words.json").read_text(encoding="utf-8")) if (d / "words.json").exists() else []
    linhas = ["| nº | início | duração | fala |", "|---|---|---|---|"]
    t = 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (s, e) in enumerate(segs):
            fala = " ".join(w["text"] for w in words if w["start"] >= s - 0.05 and w["end"] <= e + 0.05)
            linhas.append(f"| {i+1} | {t:6.2f}s | {e-s:4.2f}s | {fala} |")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + (e - s) / 2:.3f}", "-i", video,
                            "-frames:v", "1", "-vf", "scale=240:-2", f"{tmp}/{i:03d}.jpg"], check=True)
            t += e - s
        n = len(segs); cols = min(a.colunas, n); rows = -(-n // cols)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", f"{tmp}/%03d.jpg",
                        "-vf", f"tile={cols}x{rows}:padding=6:color=white", "-frames:v", "1",
                        str(d / "storyboard.jpg")], check=True)
    (d / "storyboard.md").write_text(f"# Storyboard ({n} cortes, {t:.1f}s)\n\n"
                                     "Quadros em ordem (esquerda→direita, cima→baixo) em storyboard.jpg\n\n"
                                     + "\n".join(linhas) + "\n", encoding="utf-8")
    print(f"ok -> {d/'storyboard.jpg'} e {d/'storyboard.md'}")


if __name__ == "__main__":
    main()
