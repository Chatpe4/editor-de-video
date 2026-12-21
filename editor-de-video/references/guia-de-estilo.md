# Guia de estilo — modelo

Copie para `projeto/estilo.md` e preencha a partir das referências. Os valores abaixo são o PADRÃO
(um estilo de "tutorial falado" que funciona bem em Reels); troque o que as referências mostrarem diferente.

## Formato
- Proporção: 9:16, 1080×1920, 30 fps (ou o fps do bruto).
- Duração alvo: 45–90 s. Vídeo de tutorial pode passar disso se o gancho segurar.

## Ritmo de corte
- Sem respiro morto: pausa interna máxima ~0,3 s (`cortes.py --pausa-max 0.32`).
- Punch-in alternado (1,00 → 1,08) a cada corte em tela cheia, centrado no rosto.
- Primeira frase entra no quadro 0 (nada de "oi, tudo bem").

## Layout
- Tela cheia: pessoa falando, câmera na altura dos olhos.
- Tela dividida (motion) quando a fala explica algo visual: passo a passo, número, prompt, lista, print.
  Animação em cima (fundo escuro), pessoa embaixo; divisão em ~1100 px. Volta para tela cheia em gancho, opinião e CTA.

## Motion (o que aparece em cima)
- Tipografia: Inter Tight (sans) + Instrument Serif itálico para a palavra de destaque, cor de destaque amarela (#FFD966).
- Cenas curtas (2–6 s), entram com mola suave; um elemento novo por frase.
- Tipos: título com selo ("Passo 1"), prompt sendo digitado, lista que aparece item a item, número grande contando, imagem/print.

## Legenda
- Palavra por palavra, centralizada, sombra difusa, destaque em serif amarelo (1 por página no máximo).
- Tela cheia: altura do peito (0,54). Tela dividida: centrada na linha da divisão.

## Cor
- Natural, pele bonita, preto de verdade (sem névoa). Levemente quente se o ambiente for quente.

## Som
- Voz na frente, limpa (EQ + compressor), -14 LUFS no final.
- Efeitos suaves: pop na entrada de cena/elemento, digitação em texto digitado, tic-tac em desafio/contagem, ding para fechar.
- Sem música por padrão (se a pessoa quiser, bem baixa, -28 dB abaixo da voz).

## Estrutura de fala que costuma reter
- Gancho (0–3 s) com promessa ou contradição + "assista até o final".
- Passos numerados, cada um com uma cena de motion.
- Virada (custo, erro comum, "o detalhe que ninguém conta").
- CTA único e claro (comentar palavra-chave, seguir, link).
