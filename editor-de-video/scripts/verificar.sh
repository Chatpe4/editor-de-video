#!/bin/bash
# Confere as ferramentas. Uso: bash verificar.sh
ok=1
check() { if command -v "$1" >/dev/null 2>&1; then echo "✓ $1"; else echo "✗ $1 — $2"; ok=0; fi; }
check ffmpeg  "instale: Mac 'brew install ffmpeg' | Windows 'winget install ffmpeg' | Linux 'sudo apt install ffmpeg'"
check ffprobe "vem junto com o ffmpeg"
check uv      "instale: curl -LsSf https://astral.sh/uv/install.sh | sh   (Windows: powershell -c \"irm https://astral.sh/uv/install.ps1 | iex\")"
if command -v node >/dev/null 2>&1; then echo "✓ node $(node -v) (motion com Remotion disponível)"; else echo "• node não encontrado — só precisa se for usar motion (Remotion): https://nodejs.org"; fi
if command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -hide_banner -filters 2>/dev/null | grep -q " ass " && echo "✓ ffmpeg com libass (legenda)" || { echo "✗ ffmpeg sem libass — reinstale um ffmpeg completo (brew install ffmpeg)"; ok=0; }
  ffmpeg -hide_banner -filters 2>/dev/null | grep -q "lut3d" && echo "✓ ffmpeg com lut3d (cor)" || echo "• ffmpeg sem lut3d — a correção de cor fica desativada"
fi
[ $ok = 1 ] && echo "Tudo pronto." || echo "Instale o que está com ✗ e rode de novo."
