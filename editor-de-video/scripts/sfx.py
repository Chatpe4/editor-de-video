#!/usr/bin/env python3
"""Efeitos sonoros: gera uma biblioteca própria (sintetizada, livre de direitos) e mixa
os efeitos na voz a partir de um plano.

  uv run -q --with numpy --with soundfile python sfx.py biblioteca --dir trabalho/sfx
      -> pop.wav (cute pop suave), digitar.wav, whoosh.wav, tick.wav, ding.wav, brilho.wav, clique.wav

  uv run -q --with numpy --with soundfile python sfx.py mixar --voz trabalho/voz.wav \
      --plano trabalho/sfx.json --sfx trabalho/sfx --saida trabalho/mix.wav

Plano (trabalho/sfx.json), tempos na linha do tempo FINAL (a do vídeo montado):
  {
    "eventos": [ {"t": 3.20, "som": "pop", "vol": 0.5}, {"t": 7.85, "som": "digitar", "dur": 1.4} ],
    "relogio": {"de": 12.0, "ate": 58.5, "bps": 2, "vol": 0.35}      // opcional: tic-tac contínuo
  }
- "som" é o nome de um arquivo da pasta --sfx (sem extensão). Pode trocar por um seu (.wav/.mp3).
- "dur" (opcional) corta o som; "vol" é linear (1 = original).
Padrão de gosto que funciona: efeitos SUAVES (pop bem baixinho em troca de cena/elemento, digitação
quando aparece texto sendo digitado, tic-tac só em contagem regressiva/desafio). Menos é mais.
"""
import argparse, json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf

SR = 48000


def env(n, a=0.002, r=0.08):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)


def pop():  # "cute pop": bolha curta com pitch descendo
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 380
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.035)
    return y * 0.8


def digitar(dur=1.2, cps=11):
    n = int(dur * SR); y = np.zeros(n); rng = np.random.default_rng(7)
    k = 0.0
    while k < dur - 0.05:
        i = int(k * SR); m = int(0.025 * SR)
        click = rng.normal(0, 1, m) * env(m, 0.0005, 0.004)
        body = np.sin(2 * np.pi * rng.uniform(1800, 2600) * np.arange(m) / SR) * env(m, 0.0005, 0.006) * 0.4
        y[i:i + m] += (click + body)[: n - i] * rng.uniform(0.5, 1.0)
        k += 1 / cps * rng.uniform(0.6, 1.4)
    return y / (np.abs(y).max() + 1e-9) * 0.6


def whoosh():
    n = int(0.5 * SR); t = np.arange(n) / SR
    x = np.random.default_rng(3).normal(0, 1, n)
    # ruído filtrado que "passa": envelope em sino + filtro passa-banda móvel simples
    e = np.exp(-((t - 0.22) / 0.11) ** 2)
    y = np.zeros(n); a = 0.0
    for i in range(n):
        c = 0.02 + 0.25 * e[i]
        a = a + c * (x[i] - a); y[i] = a
    y = np.diff(y, prepend=0) * e
    return y / (np.abs(y).max() + 1e-9) * 0.5


def tick():
    m = int(0.03 * SR); t = np.arange(m) / SR
    y = (np.sin(2 * np.pi * 3200 * t) * 0.6 + np.random.default_rng(1).normal(0, 0.3, m)) * env(m, 0.0003, 0.004)
    return y * 0.9


def ding():  # notificação suave (sino curto)
    n = int(1.2 * SR); t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
            [(1568, 0.6, 0.35), (3136, 0.25, 0.18), (2093, 0.3, 0.25)])
    y[: int(0.12 * SR)] *= 0.7
    y2 = np.zeros(n); off = int(0.11 * SR)
    y2[off:] = (sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
                    [(2093, 0.6, 0.4), (4186, 0.2, 0.2)]))[: n - off]
    return (y * 0.6 + y2 * 0.6) / 2.2 * env(n, 0.002, 10)


def brilho():
    n = int(0.9 * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, f in enumerate([2637, 3136, 3951, 5274]):
        o = int(k * 0.06 * SR)
        y[o:] += np.sin(2 * np.pi * f * t[: n - o]) * np.exp(-t[: n - o] / 0.18) * 0.25
    return y


def clique():
    m = int(0.02 * SR)
    return np.random.default_rng(5).normal(0, 1, m) * env(m, 0.0002, 0.002) * 0.7


def biblioteca(a):
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    for nome, fn in [("pop", pop), ("digitar", digitar), ("whoosh", whoosh), ("tick", tick),
                     ("ding", ding), ("brilho", brilho), ("clique", clique)]:
        y = fn(); sf.write(str(d / f"{nome}.wav"), y.astype(np.float32), SR)
    print(f"biblioteca -> {d} (pop, digitar, whoosh, tick, ding, brilho, clique)")


def carregar(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                                   "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def mixar(a):
    voz = carregar(a.voz)
    plano = json.loads(Path(a.plano).read_text(encoding="utf-8"))
    pasta = Path(a.sfx)
    trilha = np.zeros(len(voz) + SR * 3)
    cache = {}

    def som(nome):
        if nome not in cache:
            f = next((pasta / f"{nome}{ext}" for ext in (".wav", ".mp3", ".m4a") if (pasta / f"{nome}{ext}").exists()), None)
            if f is None:
                raise SystemExit(f"som '{nome}' não encontrado em {pasta}")
            cache[nome] = carregar(f)
        return cache[nome]

    for ev in plano.get("eventos", []):
        y = som(ev["som"])
        if ev.get("dur"):
            y = y[: int(ev["dur"] * SR)].copy(); fo = min(len(y), int(0.03 * SR)); y[-fo:] *= np.linspace(1, 0, fo)
        i = int(ev["t"] * SR)
        trilha[i:i + len(y)] += y[: len(trilha) - i] * ev.get("vol", 0.5)
    r = plano.get("relogio")
    if r:
        tk = som(r.get("som", "tick")); bps = r.get("bps", 2); k = 0
        t = r["de"]
        while t < r["ate"]:
            i = int(t * SR); g = r.get("vol", 0.35) * (1.0 if k % 2 == 0 else 0.75)  # tic mais forte, tac mais fraco
            trilha[i:i + len(tk)] += tk[: len(trilha) - i] * g
            t += 1 / bps; k += 1
    mix = voz + trilha[: len(voz)]
    pico = np.abs(mix).max()
    if pico > 0.98:
        mix *= 0.98 / pico
    sf.write(a.saida, mix.astype(np.float32), SR)
    print(f"mix -> {a.saida} ({len(plano.get('eventos', []))} efeitos{', com relógio' if r else ''})")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("biblioteca"); b.add_argument("--dir", required=True)
    m = sp.add_parser("mixar"); m.add_argument("--voz", required=True); m.add_argument("--plano", required=True)
    m.add_argument("--sfx", required=True); m.add_argument("--saida", required=True)
    a = p.parse_args()
    {"biblioteca": biblioteca, "mixar": mixar}[a.cmd](a)


if __name__ == "__main__":
    main()
