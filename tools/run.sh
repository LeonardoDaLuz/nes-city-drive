#!/bin/sh
# Abre a ROM no ares (flatpak).  Setas = direcional, X = A, Z = B, Enter = Start.
# O ares regrava o arquivo de config ao fechar: por isso ele usa uma copia em build/
cd "$(dirname "$0")/.." || exit 1
mkdir -p build; [ -f build/ares.bml ] || cp tools/ares.bml build/ares.bml
exec flatpak run dev.ares.ares --settings-file "$PWD/build/ares.bml" --no-file-prompt --system Famicom "$PWD/${1:-nes-city-drive.nes}"
