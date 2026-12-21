#!/usr/bin/env python3
"""Legenda palavra-por-palavra estilo editorial (sans bold + serif italic).

Uso (sempre via uv):
  uv run -q --with fonttools --with faster-whisper python legenda.py transcribe VIDEO --dir WORKDIR [--lang pt]
      (motor padrão: Whisper local, grátis. --motor elevenlabs usa a API da ElevenLabs, se você tiver ELEVEN_API_KEY)
  uv run -q --with fonttools python legenda.py paginate --dir WORKDIR
  uv run -q --with fonttools python legenda.py render VIDEO --dir WORKDIR --out SAIDA.mp4 [--preview]

WORKDIR/words.json   -> palavras com tempo (saída do transcribe)
WORKDIR/captions.txt -> uma página por linha; "/" quebra de linha; *palavra* = serif itálico
"""
import argparse, json, os, re, subprocess, sys, uuid, urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
FONTS = SKILL / "assets" / "fonts"
SANS_FILE, SANS_NAME = FONTS / "InterTight-SemiBold.ttf", "Inter Tight SemiBold"
SERIF_FILE, SERIF_NAME = FONTS / "InstrumentSerif-Italic.ttf", "Instrument Serif"

# Proporções do estilo editorial (base 720x1280)
EM = 0.073          # tamanho em (px) da sans / largura do vídeo
SERIF_SCALE = 1.25  # serif itálico tem x-height menor, então sobe de tamanho
TRACK = -0.025      # tracking da sans, em em
LINE_STEP = 0.98    # distância entre linhas, em em da sans
MAX_W = 0.56        # largura máxima de uma linha / largura do vídeo
TOP_Y = 0.455       # topo da primeira linha / altura do vídeo
FADE_MS = 110       # fade-in de cada palavra (~3 frames a 30fps)
HOLD = 0.9          # segura a página no máximo X s após a última palavra
MAX_LINE_WORDS = 3


# ---------- utilidades ----------
def caminho_filtro(p):
    """Caminho seguro dentro de um filtro do ffmpeg (no Windows, C:\\ quebraria o filtro)."""
    return "'" + str(p).replace("\\", "/").replace(":", "\\:") + "'"


def probe(video):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height:stream_side_data=rotation", "-of", "json", video])
    s = json.loads(out)["streams"][0]
    w, h = s["width"], s["height"]
    rot = next((abs(int(d.get("rotation", 0))) for d in s.get("side_data_list", [])), 0)
    return (h, w) if rot in (90, 270) else (w, h)


def api_key():
    for k in ("ELEVEN_API_KEY", "ELEVENLABS_API_KEY"):
        if os.environ.get(k):
            return os.environ[k]
    env = SKILL / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith(("ELEVEN_API_KEY=", "ELEVENLABS_API_KEY=")):
                return line.split("=", 1)[1].strip().strip('"')
    sys.exit("Sem chave da ElevenLabs: defina ELEVEN_API_KEY ou crie %s" % env)


class Metrics:
    """Mede larguras com fonttools, usando a mesma escala que o libass usa."""
    def __init__(self, path):
        from fontTools.ttLib import TTFont
        f = TTFont(str(path))
        self.cmap, self.hmtx, self.upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
        os2 = f["OS/2"]
        self.cell = (os2.usWinAscent + os2.usWinDescent) / self.upm  # libass: \fs = altura da célula
        self.asc = os2.usWinAscent / self.upm
        self.cap = getattr(os2, "sCapHeight", 0) / self.upm or 0.7

    def fs(self, em_px):
        return em_px * self.cell

    def width(self, text, em_px, track_em=0.0):
        adv = sum(self.hmtx[self.cmap.get(ord(c), self.cmap.get(32))][0] for c in text)
        return adv / self.upm * em_px + track_em * em_px * len(text)


def load_words(d, start=None):
    words = json.loads((Path(d) / "words.json").read_text(encoding="utf-8"))
    return [w for w in words if start is None or w["start"] >= start - 0.05]


def parse_page(line):
    """'*Acércate* tanto / a *Jesús*' -> [[('Acércate',True),('tanto',False)],[('a',False),('Jesús',True)]]"""
    out = []
    for part in line.split("/"):
        toks = []
        for tok in part.split():
            em = tok.startswith("*") and tok.endswith("*") and len(tok) > 1
            toks.append((tok.strip("*") if em else tok, em))
        if toks:
            out.append(toks)
    return out


# ---------- 1. transcrição ----------
def transcribe(a):
    if a.motor == "whisper":
        return transcribe_whisper(a)
    return transcribe_eleven(a)


def transcribe_whisper(a):
    """Whisper local (faster-whisper): sem chave, sem custo. Mesmo formato de words.json."""
    from faster_whisper import WhisperModel
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    audio = d / "audio16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", str(audio)], check=True)
    lang = {"por": "pt", "spa": "es", "eng": "en"}.get(a.lang, a.lang)
    try:
        m = WhisperModel(a.modelo, device="cpu", compute_type="int8")
    except Exception:
        m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(audio), language=lang, word_timestamps=True, vad_filter=False, beam_size=5)
    words = [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for s in segs for w in (s.words or []) if w.word.strip()]
    (d / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(dict(zip(("width", "height"), probe(a.video)))), encoding="utf-8")
    print(f"{len(words)} palavras -> {d/'words.json'}")
    print(" ".join(w["text"] for w in words))


def transcribe_eleven(a):
    d = Path(a.dir); d.mkdir(parents=True, exist_ok=True)
    audio = d / "audio.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000",
                    "-b:a", "64k", str(audio)], check=True)
    fields = {"model_id": "scribe_v1", "timestamps_granularity": "word", "tag_audio_events": "false"}
    if a.lang:
        fields["language_code"] = {"pt": "por", "es": "spa", "en": "eng"}.get(a.lang, a.lang)
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                    for k, v in fields.items())
    body += (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="audio.mp3"\r\n'
             f'Content-Type: audio/mpeg\r\n\r\n').encode() + audio.read_bytes() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                 headers={"xi-api-key": api_key(),
                                          "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=600) as r:
        res = json.load(r)
    words = [{"text": w["text"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)}
             for w in res.get("words", []) if w.get("type") == "word" and w["text"].strip()]
    (d / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(dict(zip(("width", "height"), probe(a.video)))), encoding="utf-8")
    print(f"{len(words)} palavras -> {d/'words.json'}")
    print(" ".join(w["text"] for w in words))


# ---------- 2. paginação automática ----------
def paginate(a):
    d = Path(a.dir)
    words = load_words(d, a.start)
    meta = d / "meta.json"
    W = a.width or (json.loads(meta.read_text(encoding="utf-8"))["width"] if meta.exists() else 720)
    sans, em = Metrics(SANS_FILE), EM * W
    maxw = MAX_W * W
    pages, lines, cur = [], [], []

    def flush_line():
        nonlocal cur
        if cur:
            lines.append(cur); cur = []

    def flush_page():
        nonlocal lines
        flush_line()
        if lines:
            pages.append(lines); lines = []

    cortes = [float(c) for c in (a.cortes or "").split(",") if c.strip()]
    for i, w in enumerate(words):
        gap = w["start"] - words[i - 1]["end"] if i else 0
        cruzou = i and any(words[i - 1]["start"] < c <= w["start"] for c in cortes)
        if gap > 0.45 or cruzou:
            flush_page()
        cand = " ".join(x["text"] for x in cur + [w])
        if cur and (sans.width(cand, em, TRACK) > maxw or len(cur) >= MAX_LINE_WORDS):
            flush_line()
            if len(lines) >= 2:
                pages.append(lines[:2]); lines = lines[2:]
        cur.append(w)
        t = w["text"]
        if re.search(r"[.?!…]$", t):
            flush_page()
        elif t.endswith((",", ";", ":")):
            flush_line()
            if len(lines) >= 2:
                flush_page()
    flush_page()
    txt = "\n".join(" / ".join(" ".join(x["text"] for x in ln) for ln in pg) for pg in pages)
    (d / "captions.txt").write_text(txt + "\n", encoding="utf-8")
    print(f"{len(pages)} páginas -> {d/'captions.txt'}\n")
    print(txt)


# ---------- 3. render ----------
def ass_time(t):
    t = max(t, 0)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def render(a):
    d = Path(a.dir)
    W, H = probe(a.video)
    words = load_words(d, a.start)
    pages = [parse_page(l) for l in (d / "captions.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    n = sum(len(t) for p in pages for ln in p for t in [ln])
    if n != len(words):
        sys.exit(f"captions.txt tem {n} palavras mas words.json tem {len(words)}. "
                 "Edite só a grafia / * / quebras, sem juntar ou separar palavras.")

    sans, serif = Metrics(SANS_FILE), Metrics(SERIF_FILE)
    em = EM * W * a.scale
    sem = em * SERIF_SCALE
    fs_sans, fs_serif = sans.fs(em), serif.fs(sem)
    tr_px = TRACK * em
    # --y "0.54" ou por tempo: "0:0.25,44.7:0.54" (a partir de 0s fica em 0.25, a partir de 44.7s em 0.54)
    # sufixo "c" (ex.: "0.297c") = o CENTRO visual do bloco fica nessa altura (ex.: linha da tela dividida)
    ys = sorted((float(t), v) for t, v in
                (seg.split(":") if ":" in seg else ("0", seg) for seg in (a.y or str(TOP_Y)).split(",")))
    base = max(sans.asc * em, serif.asc * sem)          # topo da caixa da linha -> linha de base
    meio = base - sans.cap * em / 2                     # topo da caixa -> meio da altura das maiúsculas

    def y_at(t, nlin=1):
        v = next((v for tt, v in reversed(ys) if t >= tt - 0.05), ys[0][1])
        if v.endswith("c"):
            return float(v[:-1]) * H - meio - (nlin - 1) * LINE_STEP * em / 2
        return float(v) * H

    def ass_cor(hexcor):
        h = hexcor.lstrip("#")
        return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&".upper()
    cor_em = ass_cor(a.cor_destaque) if a.cor_destaque else None
    # sombra: contorno preto borrado atrás da letra (a letra continua nítida por cima)
    bord, blur = (0.10 * em * a.sombra, 0.16 * em * a.sombra) if a.sombra else (0, 0)
    sombra_a = "&H70&" if a.sombra else "&HFF&"

    def word_w(t, is_em):
        return serif.width(t, sem) if is_em else sans.width(t, em, TRACK)

    def space_w(is_em):
        return serif.width(" ", sem) if is_em else sans.width(" ", em, TRACK)

    events, k = [], 0
    for pi, page in enumerate(pages):
        timed = []
        for ln in page:
            timed.append([(t, e, words[k + j]) for j, (t, e) in enumerate(ln)])
            k += len(ln)
        start = timed[0][0][2]["start"]
        last_end = timed[-1][-1][2]["end"]
        nxt = words[k]["start"] if k < len(words) else last_end + HOLD
        end = min(nxt, last_end + HOLD)
        if a.fim is not None:  # vinheta/assinatura no final: nada de legenda por cima
            if start >= a.fim:
                continue
            end = min(end, a.fim)
        widths = [sum(word_w(t, e) for t, e, _ in ln) + sum(space_w(e) for t, e, _ in ln[:-1]) for ln in timed]
        block = max(widths)
        if block > 0.92 * W:
            print(f"aviso: página {pi+1} larga demais ({block:.0f}px) — quebre a linha no captions.txt")
        y0 = y_at(start, len(timed))
        for li, ln in enumerate(timed):
            parts = []
            for j, (t, e, w) in enumerate(ln):
                t0 = int(round((w["start"] - start) * 1000))
                font = (f"\\fn{SERIF_NAME}\\i1\\fs{fs_serif:.1f}\\fsp0" if e
                        else f"\\fn{SANS_NAME}\\i0\\fs{fs_sans:.1f}\\fsp{tr_px:.2f}")
                txt = t.replace("{", "(").replace("}", ")")
                sp = " " if j < len(ln) - 1 else ""
                cor = f"\\1c{cor_em}" if e and cor_em else "\\1c&HFFFFFF&"
                # \1a = letra, \3a = sombra difusa (contorno borrado); as duas entram no mesmo fade
                parts.append(f"{{{font}{cor}\\1a&HFF&\\3a&HFF&"
                             f"\\t({t0},{t0 + FADE_MS},\\1a&H00&\\3a{sombra_a})}}{txt}{sp}")
            # espaço invisível em serif no fim: todas as linhas ganham a mesma caixa -> mesma linha de base
            parts.append(f"{{\\fn{SERIF_NAME}\\i1\\fs{fs_serif:.1f}\\alpha&HFF&}} ")
            x = round((W - (widths[li] if a.align == "center" else block)) / 2)
            y = round(y0 + li * LINE_STEP * em)
            events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Cap,,0,0,0,,"
                          f"{{\\an7\\pos({x},{y})\\bord{bord:.1f}\\blur{blur:.1f}\\3c&H000000&}}" + "".join(parts))

    shadow = "1" if a.shadow else "0"
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{SANS_NAME},{fs_sans:.1f},&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,0,{shadow},7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(events) + "\n"
    ass_path = d / "legenda.ass"
    ass_path.write_text(ass, encoding="utf-8")

    out = a.out or str(d / "legendado.mp4")
    vf = f"ass={caminho_filtro(ass_path)}:fontsdir={caminho_filtro(FONTS)}"
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y", "-i", a.video, "-vf", vf,
           "-map", "0:v:0", "-map", "0:a:0?"]  # sem trilhas de timecode/dados
    if a.preview:
        cmd += ["-t", str(a.preview)]
    # áudio sempre em AAC: .mov com MP3/PCM copiado pro MP4 fica mudo no QuickTime/Instagram
    acodec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                             "stream=codec_name", "-of", "csv=p=0", a.video],
                            capture_output=True, text=True).stdout.strip()
    ca = ["-c:a", "copy"] if acodec == "aac" else ["-c:a", "aac", "-b:a", "256k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            *ca, "-write_tmcd", "0", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(f"ok -> {out}")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("transcribe"); t.add_argument("video"); t.add_argument("--dir", required=True)
    t.add_argument("--lang", default="pt")
    t.add_argument("--motor", choices=["whisper", "elevenlabs"], default="whisper")
    t.add_argument("--modelo", default="mobiuslabsgmbh/faster-whisper-large-v3-turbo",
                   help="modelo do Whisper local (padrão: large-v3-turbo; mais leve: small)")
    g = sp.add_parser("paginate"); g.add_argument("--dir", required=True)
    g.add_argument("--width", type=int, help="largura do vídeo (px); padrão: meta.json")
    g.add_argument("--start", type=float, help="só legenda palavras a partir de X segundos")
    g.add_argument("--cortes", help='tempos (s) de troca de layout, ex.: "13.8,24.0": nenhuma página atravessa um corte')
    r = sp.add_parser("render"); r.add_argument("video"); r.add_argument("--dir", required=True)
    r.add_argument("--out"); r.add_argument("--start", type=float, help="só legenda palavras a partir de X s (igual ao paginate)")
    r.add_argument("--preview", type=float, help="renderiza só os N primeiros segundos")
    r.add_argument("--y", help='topo da 1ª linha em fração da altura (padrão 0.455); por tempo: "0:0.25,44.7:0.54"')
    r.add_argument("--align", choices=["left", "center"], default="left",
                   help="left = bloco alinhado à esquerda (referência); center = cada linha centralizada")
    r.add_argument("--scale", type=float, default=1.0, help="multiplica o tamanho da letra")
    r.add_argument("--shadow", action="store_true", help="sombra dura deslocada (antiga)")
    r.add_argument("--sombra", type=float, nargs="?", const=1.0, default=0,
                   help="sombra difusa leve atrás das letras; valor opcional = intensidade (1 = padrão)")
    r.add_argument("--fim", type=float, help="tempo (s) em que a legenda some de vez, ex.: início da assinatura do app")
    r.add_argument("--cor-destaque", help='cor das palavras em serif, ex.: "#FFD966" (amarelinho)')
    a = p.parse_args()
    {"transcribe": transcribe, "paginate": paginate, "render": render}[a.cmd](a)


if __name__ == "__main__":
    main()
