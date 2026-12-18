#!/bin/sh
# Richtet die Testumgebung ein (Ubuntu/Debian):
#   - Python-Pakete Pillow und numpy
#   - ZEsarUX (Spectrum-Next-Emulator) aus den Quellen, ohne Bildschirm und Ton -> tools/zesarux/
# tools/zesarux/ wird nicht ins Repository eingecheckt.
set -e
cd "$(dirname "$0")/.."
ZESARUX_COMMIT=a768da8d62e31ce5bc2854489751921c815892a6

SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO=sudo; fi
if command -v apt-get >/dev/null 2>&1; then
  $SUDO apt-get update -q
  $SUDO apt-get install -y -q build-essential git python3 python3-pil python3-numpy
fi

if [ ! -x tools/zesarux/src/zesarux ]; then
  mkdir -p tools/zesarux
  git -C tools/zesarux init -q
  git -C tools/zesarux remote add origin https://github.com/chernandezba/zesarux.git 2>/dev/null || true
  git -C tools/zesarux fetch -q --depth 1 origin "$ZESARUX_COMMIT"
  git -C tools/zesarux checkout -q FETCH_HEAD
  cd tools/zesarux/src
  ./configure --disable-curses --disable-cursesw --disable-aa --disable-caca --disable-xwindows \
    --disable-xext --disable-sdl --disable-fbdev --disable-dsp --disable-alsa --disable-pulse \
    --disable-sndfile --disable-linuxrealjoystick --disable-onebitspeaker > /dev/null
  make -j2 > /dev/null
  cd ../../..
fi
echo ">> Fertig. Testen mit: ./test.sh --zesarux"
