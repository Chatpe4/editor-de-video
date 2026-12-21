#!/usr/bin/env python3
"""Monta o vídeo-base: corta o bruto nos segmentos, reenquadra em 9:16, aplica a LUT e
um "punch-in" alternado nos cortes (esconde o jump cut), e junta com a voz.

Uso:
  python3 montar.py BRUTO.mp4 --dir trabalho [--lut trabalho/cor.cube] [--fps 30]
       [--formato 9:16] [--zoom 1.08] [--foco 0.5,0.4] [--sem-punch]

Gera:
  trabalho/base_video.mp4   só imagem (é o que vai para o Remotion, se tiver motion)
  trabalho/base.mp4         imagem + voz.wav (para revisar e legendar)

Detalhes que importam:
- Cada segmento sai com o número EXATO de quadros (round(dur*fps)); assim a imagem e a voz
  (cortada em amostras pelo audio.py) nunca escorregam.
- Tags de cor BT.709 em tudo: sem elas o Instagram/QuickTime mostra a imagem lavada.
"""
import argparse, json, subprocess, tempfile
from pathlib import Path


def caminho_filtro(p):
    """Caminho seguro dentro de um filtro do ffmpeg (no Windows, C:\\ quebraria o filtro)."""
    return "'" + str(p).replace("\\", "/").replace(":", "\\:") + "'"


def probe(v):
    s = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                            "stream=width,height,color_range:stream_side_data=rotation",
                                            "-of", "json", v]))["streams"][0]
    w, h = s["width"], s["height"]
    rot = next((abs(int(x.get("rotation", 0))) for x in s.get("side_data_list", [])), 0)
    return ((h, w) if rot in (90, 270) else (w, h)), s.get("color_range", "tv")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video"); p.add_argument("--dir", required=True)
    p.add_argument("--lut"); p.add_argument("--fps", type=float, default=30)
    p.add_argument("--formato", default="9:16", help="9:16, 4:5, 1:1 ou 16:9")
    p.add_argument("--largura", type=int, default=1080)
    p.add_argument("--zoom", type=float, default=1.08, help="zoom do punch-in nos cortes alternados")
    p.add_argument("--foco", default="0.5,0.42", help="centro do punch-in (x,y em fração): normalmente o rosto")
    p.add_argument("--sem-punch", action="store_true")
    p.add_argument("--nitidez", type=float, default=0.3)
    a = p.parse_args()
    d = Path(a.dir)
    segs = json.loads((d / "segmentos.json").read_text(encoding="utf-8"))
    (W, H), rng = probe(a.video)
    fw, fh = (int(x) for x in a.formato.split(":"))
    OW = a.largura; OH = int(round(OW * fh / fw / 2) * 2)
    # recorte central na proporção de saída
    if W / H > fw / fh:
        ch, cw = H, int(H * fw / fh) // 2 * 2
    else:
        cw, ch = W, int(W * fh / fw) // 2 * 2
    cx, cy = (W - cw) // 2, (H - ch) // 2
    fx, fy = (float(v) for v in a.foco.split(","))
    inr = "full" if rng == "pc" else "tv"
    tmp = Path(tempfile.mkdtemp(prefix="segs_", dir=d))
    lista = []
    for i, (s, e) in enumerate(segs):
        n = int(round((e - s) * a.fps))
        z = 1.0 if (a.sem_punch or i % 2 == 0) else a.zoom
        vf = [f"crop={cw}:{ch}:{cx}:{cy}"]
        if z != 1.0:
            zw, zh = int(cw / z) // 2 * 2, int(ch / z) // 2 * 2
            zx = int(min(max(fx * cw - zw / 2, 0), cw - zw)); zy = int(min(max(fy * ch - zh / 2, 0), ch - zh))
            vf.append(f"crop={zw}:{zh}:{zx}:{zy}")
        vf.append(f"scale={OW}:{OH}:flags=lanczos:in_range={inr}:out_range=full,format=rgb48le")
        if a.lut:
            vf.append(f"lut3d={caminho_filtro(a.lut)}:interp=tetrahedral")
        if a.nitidez:
            vf.append(f"unsharp=5:5:{a.nitidez}:5:5:0")
        vf.append(f"scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,fps={a.fps}")
        out = tmp / f"{i:03d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.4f}", "-t", f"{e - s + 0.3:.4f}", "-i", a.video,
                        "-an", "-vf", ",".join(vf), "-frames:v", str(n), "-c:v", "libx264", "-preset", "medium",
                        "-crf", "14", "-g", str(int(a.fps)), "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-colorspace", "bt709", "-color_range", "tv", str(out)], check=True)
        lista.append(f"file '{out.resolve()}'")
        print(f"\rsegmento {i+1}/{len(segs)}", end="", flush=True)
    print()
    (tmp / "lista.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
                    "-c", "copy", str(d / "base_video.mp4")], check=True)
    voz = d / "voz.wav"
    if voz.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "base_video.mp4"), "-i", str(voz),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        "-shortest", str(d / "base.mp4")], check=True)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    print(f"ok -> {d/'base_video.mp4'}" + (f" e {d/'base.mp4'}" if voz.exists() else ""))


if __name__ == "__main__":
    main()
