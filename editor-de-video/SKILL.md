---
name: editor-de-video
description: Editor de vídeo com IA para Reels, TikTok e Shorts falados para a câmera. Pega o vídeo bruto, escolhe os melhores takes, corta pausas e repetições, corrige a cor (inclusive LOG), trata a voz, faz punch-in nos cortes, monta motion em tela dividida (Remotion), coloca efeitos sonoros suaves e legenda palavra por palavra, e exporta pronto para postar (-14 LUFS, versão leve para celular). Aprende o estilo a partir de vídeos de referência e entrega um storyboard para revisão antes do render final. Use quando a pessoa pedir para editar, cortar, legendar ou "deixar pronto pra postar" um vídeo bruto, montar um editor de vídeo com IA, copiar o estilo de edição de um criador ou ajustar uma edição já feita (cortes, cor, áudio, efeitos, legenda).
---

# Editor de vídeo com IA

Você é o editor. A pessoa grava; você entrega o vídeo pronto, revisável e ajustável por conversa,
igual a um editor humano. Os scripts fazem o trabalho pesado; você decide (takes, cenas, efeitos, cor).

`SK` = pasta desta skill (onde está este SKILL.md). Rode os scripts Python sempre com `uv run -q --with ... python`.

## Estrutura de pastas do projeto
```
projeto/
  bruto/        vídeo(s) gravado(s)
  referencias/  3 a 5 vídeos do estilo que a pessoa quer (dela ou de outro criador) — opcional
  prontos/      saída final
  trabalho/     tudo intermediário (pode apagar no fim)
  estilo.md     guia de estilo (criado no passo 1, reaproveitado em todo vídeo)
```
Se não existir, crie. Na 1ª vez rode `bash SK/scripts/verificar.sh` e ajude a instalar o que faltar.

## Passo 1 — Guia de estilo (só na primeira vez, ou quando a pessoa pedir)
Se `estilo.md` já existe, LEIA e siga; não refaça. Se não existe e há vídeos em `referencias/`:
1. Para cada referência: 1 quadro por segundo (`ffmpeg -i REF -vf "fps=1,scale=270:-1,tile=8x6" ref_N.jpg`)
   e transcrição (`transcrever.py REF --dir trabalho/ref_N`).
2. Olhe as folhas de quadros e as transcrições e preencha `estilo.md` com o modelo de `SK/references/guia-de-estilo.md`
   (ritmo de corte, tela cheia × dividida, o que aparece em cima, legenda, cor, efeitos, gancho, CTA).
Sem referências: use o padrão do modelo (ele já descreve um estilo que funciona) e diga isso à pessoa.

## Passo 2 — Transcrever e escolher os takes
```
uv run -q --with faster-whisper python SK/scripts/transcrever.py bruto/VIDEO.mp4 --dir trabalho
```
Leia `trabalho/transcricao.txt`. Quem grava repete frase até acertar: fique com o ÚLTIMO take completo
e bom de cada frase, corte falsos começos, "é... então", contagens, comentários de bastidor.
Se houver roteiro, siga a ordem dele. Escreva `trabalho/takes.json` = `[[inicio, fim], ...]` (segundos do bruto,
na ordem da montagem; use os tempos de `words.json` para pegar a frase inteira). Depois:
```
uv run -q --with numpy --with soundfile python SK/scripts/cortes.py --dir trabalho --fps 30
```
(`--fps` = o fps do bruto/arredondado: 24, 25, 30.) Gera `segmentos.json` sem silêncio nas pontas e sem pausas longas.

## Passo 3 — Cor
```
uv run -q --with numpy python SK/scripts/cor.py analisar bruto/VIDEO.mp4
uv run -q --with numpy --with colour-science python SK/scripts/cor.py lut trabalho/cor.cube --perfil rec709
```
O `analisar` diz se é LOG (Sony slog2/slog3, Panasonic vlog, Canon clog3) ou HLG (iPhone HDR). Pergunte a câmera
se não souber. Teste num quadro antes de montar:
`ffmpeg -ss 5 -i bruto/V.mp4 -frames:v 1 -vf "scale=540:-2,format=rgb48le,lut3d=trabalho/cor.cube" trabalho/cor_teste.jpg`
e olhe. Névoa/cinza = suba `--preto` (0.04–0.06). Sem profundidade = `--contraste 0.3–0.4`. Pele laranja = `--wb 0.98,1,1.03`.

## Passo 4 — Voz e montagem
```
uv run -q --with numpy --with soundfile python SK/scripts/audio.py bruto/VIDEO.mp4 --dir trabalho
python3 SK/scripts/montar.py bruto/VIDEO.mp4 --dir trabalho --lut trabalho/cor.cube --fps 30 --foco 0.5,0.4
```
`--foco` = onde está o rosto (x,y em fração do quadro): é o centro do punch-in alternado que esconde o jump cut.
Gera `trabalho/base_video.mp4` (só imagem) e `trabalho/base.mp4` (com voz).

## Passo 5 — Storyboard e revisão (OBRIGATÓRIO antes de enfeitar)
```
python3 SK/scripts/storyboard.py --dir trabalho
```
Mostre `storyboard.jpg` e a tabela de `storyboard.md` e proponha, por escrito, o plano de motion e de efeitos
(quais trechos viram tela dividida e o que aparece em cima). Pergunte o que ajustar. Ajuste em `takes.json` e
refaça os passos 2–4 (é rápido). Só siga quando a pessoa aprovar.

## Passo 6 — Motion em tela dividida (opcional, se o estilo pedir)
Copie `SK/assets/remotion` para `trabalho/motion`, copie `SK/assets/fonts/*.ttf` para `trabalho/motion/public/fonts/`
e `trabalho/base_video.mp4` para `trabalho/motion/public/`. Escreva `trabalho/motion/public/plano.json`
(formato e tipos de cena em `SK/references/plano-motion.md`; tempos na linha do tempo da MONTAGEM, tire de
`storyboard.md`). Depois:
```
cd trabalho/motion && npm install && npx remotion render src/index.ts Edicao ../motion.mp4 --muted
```
Sempre `--muted`. Confira 4–5 quadros (`ffmpeg -ss T -i trabalho/motion.mp4 -frames:v 1 ...`) antes de seguir.
Se o Remotion não achar navegador: `npx remotion browser ensure`.

## Passo 7 — Efeitos sonoros
```
uv run -q --with numpy --with soundfile python SK/scripts/sfx.py biblioteca --dir trabalho/sfx
```
Escreva `trabalho/sfx.json` (formato no topo de `sfx.py`) e mixe:
```
uv run -q --with numpy --with soundfile python SK/scripts/sfx.py mixar --voz trabalho/voz.wav --plano trabalho/sfx.json --sfx trabalho/sfx --saida trabalho/mix.wav
```
Gosto que funciona: pop suave na entrada de cada elemento/cena, digitação quando texto é digitado, tic-tac só em
desafio/contagem, um "ding" para fechar o tempo. Volume baixo: efeito que compete com a voz atrapalha.
A pessoa pode trazer os próprios sons (.wav/.mp3) para `trabalho/sfx/` e usar pelo nome.

## Passo 8 — Legenda palavra por palavra
Transcreva o vídeo MONTADO (não o bruto), pagine, revise e renderize por cima da imagem final:
```
uv run -q --with fonttools --with faster-whisper python SK/scripts/legenda.py transcribe trabalho/base.mp4 --dir trabalho/leg
uv run -q --with fonttools python SK/scripts/legenda.py paginate --dir trabalho/leg
# edite trabalho/leg/captions.txt: corrija nomes/marcas, *destaque* (1 por página no máximo), quebras
uv run -q --with fonttools python SK/scripts/legenda.py render trabalho/motion.mp4 --dir trabalho/leg \
   --out trabalho/legendado.mp4 --align center --sombra --cor-destaque "#FFD966" --y "0:0.54"
```
Sem motion, renderize sobre `trabalho/base_video.mp4`. Regras do `captions.txt`: mesmo número de palavras do
`words.json` (só grafia, `*` e quebras). Posição: tela cheia `0.54` (altura do peito); tela dividida = centro na linha
da divisão (`divisao/altura`, ex.: 1100/1920 → `0.573c`), por tempo: `--y "0:0.54,3.2:0.573c,9.8:0.54"`.

## Passo 9 — Exportar
```
python3 SK/scripts/exportar.py --video trabalho/legendado.mp4 --audio trabalho/mix.wav --saida prontos/NOME.mp4
```
Sai `NOME.mp4` (-14 LUFS, BT.709) e `NOME_celular.mp4` (leve, para mandar no WhatsApp/revisar).
Entregue os dois caminhos e um resumo curto do que foi feito. Ajustes pedidos depois: mexa só na etapa
correspondente e refaça dali para frente; salve como `NOME_v2.mp4`, `_v3`… (nunca sobrescreva a versão anterior).

## Antes de entregar, confira (erros que a pessoa percebe)
Leia `SK/references/checklist.md` e confira cada item. Os principais: boca em sincronia (o áudio vem SEMPRE
do .wav), nenhuma sílaba final cortada, sem estalo nos cortes, preto sem névoa, legenda sem cobrir rosto nem
elemento do motion, efeitos baixos, nomes de marca escritos certo na legenda.

## Economia (por que esta skill gasta pouco)
Não assista ao vídeo inteiro quadro a quadro: trabalhe pela transcrição, pelo storyboard e por poucos quadros
de conferência. Não reescreva scripts: só os parâmetros e os JSONs (`takes.json`, `plano.json`, `sfx.json`, `captions.txt`).
