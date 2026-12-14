#!/bin/bash
# download-fonts.sh - Download and convert Google Fonts to WOFF2
# Requires: python3, fonttools (pip install fonttools)

set -euo pipefail

FONTS_DIR="frontend/static/fonts"
mkdir -p "$FONTS_DIR"

echo "📥 Downloading Newsreader (Variable)..."
curl -L "https://github.com/google/fonts/raw/main/ofl/newsreader/Newsreader%5Bopsz,wght%5D.ttf" \
  -o "$FONTS_DIR/Newsreader-VariableFont_opsz,wght.ttf"

echo "📥 Downloading Karla (Variable)..."
curl -L "https://github.com/google/fonts/raw/main/ofl/karla/Karla%5Bwght%5D.ttf" \
  -o "$FONTS_DIR/Karla-VariableFont_wght.ttf"

echo "🔄 Converting to WOFF2 (requires fonttools)..."
if command -v pyftsubset &> /dev/null; then
  pyftsubset "$FONTS_DIR/Newsreader-VariableFont_opsz,wght.ttf" \
    --flavor=woff2 --output-file="$FONTS_DIR/Newsreader-VariableFont_opsz,wght.woff2"
  pyftsubset "$FONTS_DIR/Karla-VariableFont_wght.ttf" \
    --flavor=woff2 --output-file="$FONTS_DIR/Karla-VariableFont_wght.woff2"
  echo "✅ WOFF2 files created"
else
  echo "⚠️  Install fonttools: pip install fonttools"
  echo "   Or use the .ttf files directly (update @font-face src)"
fi

echo "Done! Files in $FONTS_DIR/"
ls -la "$FONTS_DIR/"