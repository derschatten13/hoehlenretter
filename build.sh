#!/bin/sh
# Baut HOEHLENRETTER.nex komplett aus den Quellen.
# Benötigt nur python3 mit Pillow und numpy (kein externer Assembler).
set -e
cd "$(dirname "$0")"
mkdir -p build
cd build
echo ">> Grafik, Paletten, Kollisionskarte, Sprites"
python3 ../tools/gen_assets.py
echo ">> Musik"
python3 ../tools/gen_music.py
echo ">> Assemblieren"
python3 ../tools/build.py
