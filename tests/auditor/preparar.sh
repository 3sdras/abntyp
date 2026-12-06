#!/usr/bin/env bash
# Prepara o ambiente do auditor (VM do Cowork ou qualquer Linux/macOS):
# baixa as versões do Typst para um cache fora do repositório e confere as
# ferramentas usadas pelos scripts. Rodar uma vez por sessão (a VM é zerada).
#
# Uso:  bash tests/auditor/preparar.sh [versão ...]
#       (padrão: 0.14.2 0.15.1 — a primeira vira o `typst` padrão;
#        0.14.x é o `compiler` mínimo declarado em typst.toml desde a auditoria da 6023:2025)
set -euo pipefail
CACHE="${ABNTYP_AUDITOR_CACHE:-$HOME/.cache/abntyp-auditor}"
VERSOES=("$@")
[ ${#VERSOES[@]} -eq 0 ] && VERSOES=(0.14.2 0.15.1)

ARCH=$(uname -m)
case "$(uname -s)" in
  Linux)  ALVO="$ARCH-unknown-linux-musl" ;;
  Darwin) [ "$ARCH" = arm64 ] && ARCH=aarch64; ALVO="$ARCH-apple-darwin" ;;
  *) echo "Sistema não suportado: $(uname -s)"; exit 1 ;;
esac

mkdir -p "$CACHE/bin"
for v in "${VERSOES[@]}"; do
  bin="$CACHE/bin/typst-$v"
  if [ ! -x "$bin" ]; then
    tmp=$(mktemp -d)
    curl -fsSL "https://github.com/typst/typst/releases/download/v$v/typst-$ALVO.tar.xz" | tar -xJ -C "$tmp"
    mv "$tmp"/typst-*/typst "$bin"
    rm -rf "$tmp"
  fi
  echo "typst $v: $("$bin" --version | head -1)"
done
ln -sf "$CACHE/bin/typst-${VERSOES[0]}" "$CACHE/bin/typst"

python3 -c 'import pdfplumber' 2>/dev/null \
  || pip install --quiet --user pdfplumber 2>/dev/null \
  || pip install --quiet --break-system-packages pdfplumber
echo "pdfplumber: $(python3 -c 'import pdfplumber; print(pdfplumber.__version__)')"

python3 -c 'import fontTools' 2>/dev/null \
  || pip install --quiet --user fonttools 2>/dev/null \
  || pip install --quiet --break-system-packages fonttools
python3 "$(dirname "$0")/fontes.py"

for t in git rsync pdftotext pdftoppm tesseract; do
  printf '%s: %s\n' "$t" "$(command -v "$t" || echo AUSENTE)"
done
if [ "$(fc-list 2>/dev/null | grep -ci 'Liberation Serif' || true)" -gt 0 ]; then
  echo "fonte Liberation Serif: ok"
else
  echo "fonte Liberation Serif: AUSENTE (Debian/Ubuntu: apt install fonts-liberation)"
fi
if [ "$(tesseract --list-langs 2>&1 | grep -cx por || true)" -gt 0 ]; then
  echo "tesseract (por): ok"
else
  echo "tesseract (por): ausente — só para normas em PDF-imagem. Instalar:"
  echo "  mkdir -p $CACHE/tessdata && cp /usr/share/tesseract-ocr/*/tessdata/osd.traineddata $CACHE/tessdata/ 2>/dev/null; curl -fsSL -o $CACHE/tessdata/por.traineddata https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata && export TESSDATA_PREFIX=$CACHE/tessdata"
fi
echo
echo "Os scripts do kit acham o Typst e as fontes sozinhos. Para a suíte tests/run_tests.py:"
echo "  PATH=\"$CACHE/bin:\$PATH\" TYPST_FONT_PATHS=\"$CACHE/fontes\" python3 tests/run_tests.py"
echo "  (ou: python3 tests/auditor/rodar_casos.py --suite, que roda em todas as versões)"
