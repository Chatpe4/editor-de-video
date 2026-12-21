// Motion genérico: pega o vídeo-base (já cortado e colorido) e, nos trechos de "cenas",
// divide a tela: animação em cima, a pessoa embaixo. Tudo vem de public/plano.json.
// Renderize SEM áudio (--muted): o som final é juntado depois pelo exportar.py (evita atraso de ~40 ms).
import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import plano from '../public/plano.json';

type Cena = {de: number; ate: number; tipo: string; [k: string]: any};
const P = plano as any;
const T = {fundo: '#0d0d10', card: '#18181d', borda: '#2c2c34', texto: '#f4f1ea', apagado: '#9b978e', destaque: '#FFD966', ...(P.tema || {})};
const SANS = '"Inter Tight", system-ui, sans-serif';
const SERIF = '"Instrument Serif", serif';
const DIV: number = P.divisao ?? 1100;

const Fontes: React.FC = () => (
  <style>{`
    @font-face { font-family: 'Inter Tight'; src: url(${staticFile('fonts/InterTight-SemiBold.ttf')}); font-weight: 400 800; font-display: block; }
    @font-face { font-family: 'Instrument Serif'; font-style: italic; src: url(${staticFile('fonts/InstrumentSerif-Italic.ttf')}); font-display: block; }
  `}</style>
);

const useT = () => useCurrentFrame() / useVideoConfig().fps;
const useMola = (em: number) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  return spring({frame: f - Math.round(em * fps), fps, config: {damping: 15, stiffness: 170, mass: 0.8}});
};
const saida = (t: number, ate: number) => interpolate(t, [ate - 0.2, ate], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

// "*palavra*" vira serif itálico na cor de destaque
const Rico: React.FC<{txt: string}> = ({txt}) => (
  <>{txt.split(/(\*[^*]+\*)/).map((p, i) => p.startsWith('*') && p.endsWith('*')
    ? <span key={i} style={{fontFamily: SERIF, fontStyle: 'italic', color: T.destaque, fontWeight: 400, fontSize: '1.12em'}}>{p.slice(1, -1)}</span>
    : <span key={i}>{p}</span>)}</>
);

const Entra: React.FC<{em: number; ate: number; children: React.ReactNode; style?: React.CSSProperties}> = ({em, ate, children, style}) => {
  const t = useT(); const s = useMola(em);
  if (t < em) return null;
  return <div style={{transform: `translateY(${(1 - s) * 24}px) scale(${0.92 + 0.08 * s})`, opacity: Math.min(1, s * 1.4) * saida(t, ate), ...style}}>{children}</div>;
};

const Selo: React.FC<{txt?: string}> = ({txt}) => txt ? (
  <div style={{display: 'inline-block', fontFamily: SERIF, fontStyle: 'italic', color: T.destaque, fontSize: 40, marginBottom: 18}}>{txt}</div>
) : null;

const CenaTitulo: React.FC<{c: Cena}> = ({c}) => (
  <Entra em={c.de} ate={c.ate} style={{textAlign: 'center'}}>
    <Selo txt={c.selo} />
    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 84, color: T.texto, letterSpacing: '-0.03em', lineHeight: 1.05}}><Rico txt={c.titulo} /></div>
    {c.sub && <div style={{fontFamily: SANS, fontSize: 40, color: T.apagado, marginTop: 22}}>{c.sub}</div>}
  </Entra>
);

const CenaDigitando: React.FC<{c: Cena}> = ({c}) => {
  const t = useT();
  const dur = c.duracaoDigitacao ?? Math.min(2.4, (c.ate - c.de) * 0.6);
  const n = Math.floor(interpolate(t, [c.de + 0.3, c.de + 0.3 + dur], [0, c.texto.length], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const cursor = Math.floor(t * 2) % 2 === 0;
  return (
    <Entra em={c.de} ate={c.ate}>
      <div style={{width: 880, background: T.card, border: `2px solid ${T.borda}`, borderRadius: 34, padding: '34px 40px', boxShadow: '0 30px 80px rgba(0,0,0,.45)'}}>
        <Selo txt={c.selo ?? 'Prompt'} />
        <div style={{fontFamily: SANS, fontSize: 40, lineHeight: 1.35, color: T.texto, minHeight: 160}}>
          {c.texto.slice(0, n)}<span style={{opacity: cursor ? 1 : 0, color: T.destaque}}>|</span>
        </div>
      </div>
    </Entra>
  );
};

const CenaLista: React.FC<{c: Cena}> = ({c}) => {
  const passo = Math.min(0.7, (c.ate - c.de - 0.6) / Math.max(1, c.itens.length));
  return (
    <div style={{width: 880}}>
      <Entra em={c.de} ate={c.ate}><div style={{fontFamily: SANS, fontWeight: 700, fontSize: 70, color: T.texto, marginBottom: 34, letterSpacing: '-0.02em'}}><Rico txt={c.titulo} /></div></Entra>
      {c.itens.map((it: string, i: number) => (
        <Entra key={i} em={c.de + 0.35 + i * passo} ate={c.ate}>
          <div style={{display: 'flex', alignItems: 'center', gap: 22, background: T.card, border: `2px solid ${T.borda}`, borderRadius: 26, padding: '22px 30px', marginBottom: 18}}>
            <div style={{width: 18, height: 18, borderRadius: 9, background: T.destaque, flex: 'none'}} />
            <div style={{fontFamily: SANS, fontSize: 42, color: T.texto}}><Rico txt={it} /></div>
          </div>
        </Entra>
      ))}
    </div>
  );
};

const CenaNumero: React.FC<{c: Cena}> = ({c}) => {
  const t = useT();
  const v = interpolate(t, [c.de + 0.2, c.de + 1.4], [0, c.valor], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const casas = c.casas ?? (Number.isInteger(c.valor) ? 0 : 1);
  return (
    <Entra em={c.de} ate={c.ate} style={{textAlign: 'center'}}>
      <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 240, color: T.destaque, lineHeight: 1}}>{c.prefixo ?? ''}{v.toFixed(casas).replace('.', ',')}{c.sufixo ?? ''}</div>
      {c.rotulo && <div style={{fontFamily: SANS, fontSize: 46, color: T.texto, marginTop: 10}}><Rico txt={c.rotulo} /></div>}
    </Entra>
  );
};

const CenaImagem: React.FC<{c: Cena}> = ({c}) => {
  const t = useT();
  const z = interpolate(t, [c.de, c.ate], [1, 1.06]);
  return (
    <Entra em={c.de} ate={c.ate} style={{textAlign: 'center'}}>
      <div style={{width: 820, height: 620, borderRadius: 34, overflow: 'hidden', border: `2px solid ${T.borda}`, boxShadow: '0 30px 80px rgba(0,0,0,.45)'}}>
        {c.tipo === 'video'
          ? <OffthreadVideo src={staticFile(c.src)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
          : <Img src={staticFile(c.src)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${z})`}} />}
      </div>
      {c.legenda && <div style={{fontFamily: SANS, fontSize: 38, color: T.apagado, marginTop: 22}}><Rico txt={c.legenda} /></div>}
    </Entra>
  );
};

const CENAS: Record<string, React.FC<{c: Cena}>> = {titulo: CenaTitulo, digitando: CenaDigitando, lista: CenaLista, numero: CenaNumero, imagem: CenaImagem, video: CenaImagem};

const Cronometro: React.FC = () => {
  const t = useT(); const cr = P.cronometro;
  if (!cr || t < cr.de) return null;
  const s = Math.max(0, Math.min(t, cr.ate ?? 1e9) - cr.de);
  const mm = String(Math.floor(s / 60)).padStart(2, '0'), ss = String(Math.floor(s % 60)).padStart(2, '0'), cs = String(Math.floor((s * 100) % 100)).padStart(2, '0');
  const ent = interpolate(t, [cr.de, cr.de + 0.3], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: cr.x ?? 250, top: cr.y ?? 1430, transform: `translate(-50%,-50%) scale(${0.9 + 0.1 * ent})`, opacity: ent}}>
      <div style={{background: 'rgba(255,255,255,.96)', borderRadius: 26, padding: '10px 30px 14px', textAlign: 'center', boxShadow: '0 14px 40px rgba(0,0,0,.35)'}}>
        {cr.rotulo && <div style={{fontFamily: SANS, fontWeight: 500, fontSize: 18, color: '#555'}}>{cr.rotulo}</div>}
        <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 62, color: '#111', fontVariantNumeric: 'tabular-nums', lineHeight: 1}}>
          {mm}:{ss}<span style={{fontSize: 30, color: '#999'}}>,{cs}</span>
        </div>
      </div>
    </div>
  );
};

export const Edicao: React.FC = () => {
  const t = useT();
  const cena = (P.cenas as Cena[]).find((c) => t >= c.de && t < c.ate);
  const video = staticFile(P.video ?? 'base_video.mp4');
  const Comp = cena ? CENAS[cena.tipo] : null;
  return (
    <AbsoluteFill style={{background: T.fundo}}>
      <Fontes />
      {cena ? (
        <>
          <div style={{position: 'absolute', left: 0, top: DIV - 280, width: 1080, height: 1920 - DIV + 280, overflow: 'hidden'}}>
            <OffthreadVideo src={video} muted style={{position: 'absolute', left: 0, top: P.deslocamentoRosto ?? -50, width: 1080, height: 1920}} />
          </div>
          <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: DIV, display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: `radial-gradient(120% 82% at 50% 36%, #17171d 0%, ${T.fundo} 70%)`,
            WebkitMaskImage: `linear-gradient(180deg, #000 0px, #000 ${DIV - 250}px, rgba(0,0,0,.6) ${DIV - 140}px, rgba(0,0,0,0) ${DIV}px)`,
            maskImage: `linear-gradient(180deg, #000 0px, #000 ${DIV - 250}px, rgba(0,0,0,.6) ${DIV - 140}px, rgba(0,0,0,0) ${DIV}px)`}}>
            <div style={{marginTop: -80}}>{Comp && <Comp c={cena} />}</div>
          </div>
        </>
      ) : (
        <OffthreadVideo src={video} muted style={{width: 1080, height: 1920}} />
      )}
      <Cronometro />
    </AbsoluteFill>
  );
};
