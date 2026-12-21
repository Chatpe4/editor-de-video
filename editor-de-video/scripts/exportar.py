#!/usr/bin/env python3
"""Exportação final: junta a imagem final (com legenda/motion) com o áudio final (voz + efeitos),
normaliza o volume para redes sociais e gera a versão leve para celular.

Uso:
  python3 exportar.py --video trabalho/legendado.mp4 --audio trabalho/mix.wav --saida prontos/meu-video.mp4

Regras (aprendizados que evitam retrabalho):
- O áudio SEMPRE vem do .wav (voz.wav ou mix.wav), nunca de um mp4 intermediário. Encoders de AAC
  (Remotion, legenda etc.) podem atrasar o som em ~40 ms, e a boca fica fora de sincronia.
- Loudness -14 LUFS / pico -1 dBTP (padrão Instagram/TikTok/YouTube).
- Tags BT.709 + faixa "tv", para não abrir lavado no celular.
"""
import argparse, subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True); p.add_argument("--audio", required=True)
    p.add_argument("--saida", required=True)
    p.add_argument("--lufs", type=float, default=-14)
    p.add_argument("--sem-celular", action="store_true")
    a = p.parse_args()
    out = Path(a.saida); out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", a.audio, "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-bsf:v",
                    "h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
                    "-af", f"loudnorm=I={a.lufs}:TP=-1.0:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print(f"ok -> {out}")
    if not a.sem_celular:
        cel = out.with_name(out.stem + "_celular.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", "scale=720:-2:flags=lanczos",
                        "-c:v", "libx264", "-preset", "slow", "-b:v", "1.9M", "-maxrate", "2.4M", "-bufsize", "4M",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                        "-c:a", "copy", "-movflags", "+faststart", str(cel)], check=True)
        print(f"ok -> {cel}")


if __name__ == "__main__":
    main()
