# Editor de Vídeo com IA

Skill para o **Claude Code** que edita vídeos falados (Reels, TikTok e Shorts) por conversa. Você grava, o Claude edita e você aprova antes do resultado final.

Material da **SEGROB Estratégia** para alunos.

## O que ela faz

- Escolhe os melhores takes e corta pausas e repetições
- Corrige a cor e trata a voz
- Coloca legenda palavra por palavra
- Adiciona efeitos sonoros suaves e, se você quiser, animações em tela dividida
- Mostra um storyboard para você aprovar
- Exporta pronto para postar, com uma versão leve para celular

## 1. Instale os programas

Você precisa do [Claude Code](https://claude.com/claude-code), do **ffmpeg** e do **uv**. O **Node.js** só é necessário para as animações.

**Windows** (PowerShell):

```powershell
winget install Gyan.FFmpeg
winget install astral-sh.uv
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
```

**Mac** (Terminal, com [Homebrew](https://brew.sh)):

```bash
brew install ffmpeg uv python node
```

Feche e abra o Claude Code depois de instalar.

## 2. Instale a skill

1. Nesta página, clique em **Code > Download ZIP** e extraia o arquivo.
2. Copie a pasta `editor-de-video` (a que tem o arquivo `SKILL.md` dentro) para a pasta de skills:
   - **Windows:** `C:\Users\SEU_USUARIO\.claude\skills\`
   - **Mac:** `~/.claude/skills/`
3. Se a pasta `skills` não existir, crie.
4. Reinicie o Claude Code.

O caminho final deve ficar assim: `.claude/skills/editor-de-video/SKILL.md`

## 3. Edite o primeiro vídeo

1. Crie uma pasta para o projeto e, dentro dela, uma pasta `bruto` com o seu vídeo.
2. Se quiser copiar um estilo, coloque de 3 a 5 vídeos na pasta `referencias`.
3. Abra o Claude Code na pasta do projeto e peça:

> Edita o vídeo da pasta bruto: corta as pausas, corrige a cor, coloca legenda e deixa pronto para postar.

O vídeo final sai na pasta `prontos`. Para ajustar, é só pedir: "tira o segundo corte", "legenda mais alta", "menos efeito sonoro".

## Bom saber

- **Na primeira vez demora mais:** o modelo de transcrição é baixado uma única vez.
- **A transcrição é gratuita** e roda no seu computador. A ElevenLabs é opcional e exige chave própria. Nunca compartilhe a sua chave.
- **Windows:** se `python3` não funcionar, peça ao Claude para usar `python`.
- **Computador lento:** peça para usar o modelo de transcrição `small`. É mais rápido e menos preciso.
- **Sempre revise** cortes, nomes e números da legenda antes de publicar.

## Licenças de terceiros

- As fontes Inter Tight e Instrument Serif usam a SIL Open Font License 1.1 (textos em `editor-de-video/assets/fonts`).
- As animações usam o [Remotion](https://www.remotion.dev/docs/license), que pode exigir licença paga conforme o tamanho da empresa. Confira antes de usar.
