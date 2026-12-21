#!/usr/bin/env python3
"""Cor: diagnostica o bruto e gera uma LUT .cube (log -> Rec.709 ou só correção de contraste).

  uv run -q --with numpy python cor.py analisar BRUTO.mp4
      -> mede pretos/brancos/saturação e diz se parece LOG (S-Log, V-Log, C-Log...) ou vídeo normal.

  uv run -q --with numpy --with colour-science python cor.py lut SAIDA.cube --perfil slog3
      [--preto 0.035] [--contraste 0.25] [--exposicao 0] [--saturacao 1.0] [--wb 1,1,1]

Perfis: rec709 (vídeo normal de celular/câmera), slog2, slog3, vlog, clog3, hlg (iPhone HDR).
Regra de ouro (aprendizado): a "névoa" acinzentada vem de PRETO LEVANTADO. Suba --preto
(0.03–0.06) antes de mexer no contraste; contraste demais estoura a pele.
"""
import argparse, json, subprocess, sys
import numpy as np


def analisar(a):
    stats = []
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", a.video]).decode().strip() or 10)
    for t in np.linspace(dur * 0.1, dur * 0.9, 6):
        out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", a.video, "-frames:v", "1",
                              "-vf", "scale=480:-2,signalstats,metadata=print:file=-", "-f", "null", "-"],
                             capture_output=True, text=True).stdout
        kv = dict(l.split("=", 1) for l in out.split() if "=" in l and l.startswith("lavfi.signalstats"))
        g = lambda k: float(kv.get("lavfi.signalstats." + k, "nan"))
        stats.append((g("YLOW"), g("YAVG"), g("YHIGH"), g("SATAVG")))
    lo, avg, hi, sat = np.nanmedian(np.array(stats), 0)
    info = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height,r_frame_rate,color_range,color_transfer,color_primaries,pix_fmt",
                                    "-of", "json", a.video]).decode()
    print(json.dumps(json.loads(info)["streams"][0], indent=1))
    print(f"\nY baixo(p10) {lo:.0f} | Y médio {avg:.0f} | Y alto(p90) {hi:.0f} | saturação média {sat:.1f}  (escala 0-255)")
    if lo > 45 and hi < 200 and sat < 35:
        print("=> PARECE LOG (imagem lavada, sem preto e sem saturação). Descubra o perfil da câmera "
              "(Sony: slog2/slog3; Panasonic: vlog; Canon: clog3) e gere a LUT com --perfil.")
    elif "arib-std-b67" in info:
        print("=> HLG/HDR (comum em iPhone). Use --perfil hlg.")
    else:
        print(f"=> Vídeo normal (Rec.709). Use --perfil rec709. "
              f"{'Pretos levantados: suba --preto para 0.04-0.06.' if lo > 30 else 'Pretos ok.'}")


def lut(a):
    import colour
    N = 33
    g = np.linspace(0, 1, N)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    perfis = {
        "slog2": (lambda v: colour.models.log_decoding_SLog2(v, in_normalised_code_value=True), "S-Gamut"),
        "slog3": (lambda v: colour.models.log_decoding_SLog3(v, in_normalised_code_value=True), "S-Gamut3.Cine"),
        "vlog": (colour.models.log_decoding_VLog, "V-Gamut"),
        "clog3": (lambda v: colour.models.log_decoding_CanonLog3(v, in_normalised_code_value=True), "Cinema Gamut"),
    }
    if a.perfil in perfis:
        dec, gamut = perfis[a.perfil]
        lin = dec(rgb)
        M = colour.matrix_RGB_to_RGB(colour.RGB_COLOURSPACES[gamut], colour.RGB_COLOURSPACES["ITU-R BT.709"])
        lin = np.maximum(lin @ M.T, 0) * 2 ** a.exposicao * np.array(a.wb)
        Lw = 6.0
        lin = lin * (1 + lin / (Lw * Lw)) / (1 + lin) * 1.25  # ombro suave: não estoura a pele
        t = np.clip(lin, 0, 1)
        v = np.where(t < 0.018, 4.5 * t, 1.099 * np.power(t, 0.45) - 0.099)
    elif a.perfil == "hlg":
        lin = colour.models.oetf_inverse_ARIBSTDB67(rgb) * 2 ** a.exposicao * np.array(a.wb)
        t = np.clip(lin / (1 + lin) * 1.6, 0, 1)
        v = np.where(t < 0.018, 4.5 * t, 1.099 * np.power(t, 0.45) - 0.099)
    else:  # rec709: só correção
        v = np.clip(rgb * 2 ** a.exposicao * np.array(a.wb), 0, 1)
    v = np.clip((v - a.preto) / (1 - a.preto), 0, 1)                    # ponto de preto (tira a névoa)
    L = (v @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
    Ls = (1 - a.contraste) * L + a.contraste * (L * L * (3 - 2 * L))     # curva em S suave
    v = np.where(L > 1e-4, v * (Ls / np.maximum(L, 1e-4)), Ls)
    L2 = (v @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
    v = np.clip(L2 + (v - L2) * a.saturacao, 0, 1)
    with open(a.saida, "w") as f:
        f.write(f'TITLE "editor-de-video {a.perfil}"\nLUT_3D_SIZE {N}\n')
        for row in v:
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")
    print(f"ok -> {a.saida}")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("analisar"); x.add_argument("video")
    y = sp.add_parser("lut"); y.add_argument("saida")
    y.add_argument("--perfil", default="rec709", choices=["rec709", "slog2", "slog3", "vlog", "clog3", "hlg"])
    y.add_argument("--preto", type=float, default=0.035)
    y.add_argument("--contraste", type=float, default=0.25)
    y.add_argument("--exposicao", type=float, default=0.0, help="em stops (+0.3 clareia)")
    y.add_argument("--saturacao", type=float, default=1.0)
    y.add_argument("--wb", type=lambda s: [float(v) for v in s.split(",")], default=[1, 1, 1],
                   help="ganho R,G,B (ex.: 1.03,1,0.95 esquenta)")
    a = p.parse_args()
    {"analisar": analisar, "lut": lut}[a.cmd](a)


if __name__ == "__main__":
    main()
