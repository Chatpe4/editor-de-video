#!/usr/bin/env python3
"""Refina os trechos escolhidos (takes bons) em cortes finais: tira silêncio das pontas,
corta pausas longas no meio e alinha tudo no grid de quadros.

Entrada: trabalho/takes.json  -> [[inicio, fim], ...] em segundos do BRUTO, na ordem da montagem
         (o Claude escreve esse arquivo lendo a transcricao.txt: um par por frase/take que fica).
Saída:   trabalho/segmentos.json -> [[inicio, fim], ...] prontos para montar.py e cortar_audio.py

Uso:
  uv run -q --with numpy --with soundfile python cortes.py --dir trabalho [--fps 30]
      [--limiar -38] [--pausa-max 0.32] [--folga 0.10]

Por que assim (aprendizados):
- A energia é medida também no sinal "derivado" (realça agudos), senão o fim de palavras com
  S/X/F (sibilantes, pouca energia) é tratado como silêncio e o corte come o "s".
- A folga depois da última sílaba é maior que a de antes da primeira: corte que respira no fim
  soa natural; corte colado no fim soa como glitch.
"""
import argparse, json
from pathlib import Path
import numpy as np, soundfile as sf


def energia_db(x, sr, hop):
    n = len(x) // hop
    fr = x[: n * hop].reshape(n, hop)
    d = np.diff(x, prepend=x[0])[: n * hop].reshape(n, hop)  # ênfase em agudos (sibilantes)
    e1 = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    e2 = 20 * np.log10(np.sqrt((d ** 2).mean(1)) + 1e-9) + 6.0
    return np.maximum(e1, e2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", required=True)
    p.add_argument("--audio", help="padrão: DIR/audio16k.wav")
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--limiar", type=float, default=None, help="dB abaixo do qual é silêncio (padrão: automático)")
    p.add_argument("--pausa-max", type=float, default=0.32, help="pausa interna maior que isso é cortada (s)")
    p.add_argument("--folga", type=float, default=0.10, help="respiro mantido em volta da fala (s)")
    a = p.parse_args()
    d = Path(a.dir)
    x, sr = sf.read(str(a.audio or d / "audio16k.wav"))
    x = x if x.ndim == 1 else x.mean(1)
    hop = int(sr / 100)  # 10 ms
    db = energia_db(x, sr, hop)
    # limiar automático: piso de ruído (percentil 10) + 12 dB, sem passar de -30
    th = a.limiar if a.limiar is not None else min(-30.0, float(np.percentile(db, 10)) + 12.0)
    fala = db > th
    takes = json.loads((d / "takes.json").read_text(encoding="utf-8"))
    q = lambda t: round(round(t * a.fps) / a.fps, 4)  # grid de quadros
    out = []
    for s, e in takes:
        i, j = int(s * 100), min(int(e * 100), len(fala) - 1)
        while i < j and not fala[i]: i += 1
        while j > i and not fala[j]: j -= 1
        if j <= i:
            continue
        st = max(0.0, s - 0.02, i / 100 - a.folga * 0.7)  # nunca antes do início do vídeo
        en = min(e + 0.06, j / 100 + a.folga * 1.4)
        cs, run = st, None
        for k in range(int(st * 100), int(en * 100)):
            if not fala[min(k, len(fala) - 1)]:
                run = k if run is None else run
            else:
                if run is not None and (k - run) / 100 > a.pausa_max:
                    out.append([cs, run / 100 + a.folga * 1.4]); cs = k / 100 - a.folga * 0.7
                run = None
        out.append([cs, en])
    segs = []
    for s, e in out:
        s, e = q(s), q(e)
        if e - s < 0.2:
            continue
        if segs and s < segs[-1][1]:  # sobreposição -> emenda contínua
            s = segs[-1][1]
        segs.append([s, e])
    (d / "segmentos.json").write_text(json.dumps(segs), encoding="utf-8")
    tot = sum(e - s for s, e in segs)
    print(f"limiar {th:.1f} dB | {len(takes)} takes -> {len(segs)} segmentos | duração final {tot:.2f}s")


if __name__ == "__main__":
    main()
