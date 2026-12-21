# Checklist antes de entregar

Cada item vem de um erro real que quem assiste percebe. Confira com quadros e trechos curtos, não assistindo tudo.

## Áudio
- [ ] **Sincronia**: o áudio final vem do `.wav` (voz.wav/mix.wav) juntado no `exportar.py`. Nunca use o áudio de um
      mp4 intermediário (Remotion/legenda): o AAC pode atrasar ~40 ms e a boca sai do tempo.
- [ ] **Fim de palavra inteiro**: ouça 3–4 cortes (`ffmpeg -ss T-1 -t 2 -i final.mp4 corte.m4a`). Se algum "s"/"x"
      final sumiu, aumente `--folga` no `cortes.py` (0.12–0.15) e refaça.
- [ ] **Sem estalo/glitch** nos cortes (o `audio.py` já faz micro-fade; se ainda estalar, o corte caiu no meio de sílaba: mova o take).
- [ ] **Ruído/respiração** estranha no fim de frase: corte o take antes, ou use `--pausa-max` menor.
- [ ] Loudness ≈ -14 LUFS (`ffmpeg -i final.mp4 -af ebur128 -f null - 2>&1 | grep " I:"`).
- [ ] Efeitos audíveis mas atrás da voz. Pessoa disse "quase não ouvi" → +4 a +6 dB; "chamou atenção demais" → -6 dB.

## Imagem
- [ ] Preto de verdade (sem névoa) e pele natural; compare `cor_teste.jpg` com um quadro da referência.
- [ ] Punch-in não corta testa/queixo (ajuste `--foco`).
- [ ] Nenhum quadro preto/congelado na emenda dos segmentos.

## Motion e legenda
- [ ] Legenda não cobre o rosto nem elementos da animação; na tela dividida fica na linha da divisão.
- [ ] Nomes de marca/produto certos na legenda (o Whisper erra: "Cloud" × "Claude", nomes próprios).
- [ ] Cada cena de motion bate com a frase que está sendo dita (entra no começo da frase, sai no fim).
- [ ] Números/valores da tela iguais aos falados.

## Entrega
- [ ] `prontos/NOME.mp4` + `prontos/NOME_celular.mp4`, versão nova com sufixo `_vN` (não sobrescrever).
- [ ] Resumo curto do que mudou nesta versão e do que ficou pendente.
