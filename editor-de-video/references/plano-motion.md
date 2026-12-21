# plano.json — motion em tela dividida (assets/remotion)

Tempos em segundos na linha do tempo da MONTAGEM (a do `base_video.mp4`; use `storyboard.md`).
Fora de uma cena, o vídeo fica em tela cheia. Dentro, divide: cena em cima, pessoa embaixo.

```json
{
  "fps": 30,
  "duracao": 62.4,                       // = duração do base_video.mp4 (ffprobe)
  "video": "base_video.mp4",
  "tema": {"fundo": "#0d0d10", "card": "#18181d", "borda": "#2c2c34", "texto": "#f4f1ea", "apagado": "#9b978e", "destaque": "#FFD966"},
  "divisao": 1100,                       // altura (px) onde termina a área da animação
  "deslocamentoRosto": -50,              // sobe/desce a pessoa na metade de baixo (negativo = sobe)
  "cenas": [ ... ],
  "cronometro": {"de": 12.4, "ate": 58.0, "rotulo": "@perfil", "x": 250, "y": 1430}   // ou null
}
```

Em textos, `*palavra*` vira serif itálico na cor de destaque.

| tipo | campos | uso |
|---|---|---|
| `titulo` | `selo`, `titulo`, `sub` | abrir um passo: "Passo 1" / "Monta o *ambiente*" |
| `digitando` | `selo`, `texto`, `duracaoDigitacao` | prompt/comando sendo digitado (combine com som `digitar`) |
| `lista` | `titulo`, `itens[]` | itens aparecem um a um (combine com `pop` em cada item) |
| `numero` | `valor`, `prefixo`, `sufixo`, `rotulo`, `casas` | número grande contando: "≈ 50%", "R$ 12" |
| `imagem` | `src` (arquivo em public/), `legenda` | print, foto, resultado |
| `video` | `src` (arquivo em public/), `legenda` | gravação de tela, exemplo |

Cada cena: `{"de": 3.2, "ate": 7.8, "tipo": "...", ...}`. Uma cena por vez (sem sobrepor).
Para cenas novas (ex.: comparação lado a lado), crie um componente em `src/Edicao.tsx` e registre no mapa `CENAS`.

Prévia rápida de um quadro: `npx remotion still src/index.ts Edicao ../q.jpg --frame=N --scale=0.4`.
