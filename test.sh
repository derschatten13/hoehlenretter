#!/bin/sh
# Automatische Tests.
#   ./test.sh            schnelle Tests im eigenen Python-Emulator (tools/emu.py)
#   ./test.sh --zesarux  zusätzlich im echten Next-Emulator ZEsarUX (vorher tools/setup_ubuntu.sh)
set -e
cd "$(dirname "$0")/build"
export PYTHONPATH="$PWD/../tools:$PWD/../tools/test"
echo ">> Durchspielen (eigener Emulator)"
python3 ../tools/test/bot_intern.py
echo ">> Tod und Neustart"
python3 ../tools/test/tod_und_neustart.py
echo ">> Laterne / Dunkelheit"
python3 ../tools/test/licht_aus.py

if [ "$1" = "--zesarux" ]; then
  ZX="$PWD/../tools/zesarux/src"
  for t in zesarux_durchspielen zesarux_licht; do
    echo ">> $t (ZEsarUX)"
    (cd "$ZX" && ./zesarux --noconfigfile --machine TBBlue --tbblue-fast-boot-mode --vo null --ao null \
        --enable-remoteprotocol --nosplash --quickexit --realvideo "$OLDPWD/HOEHLENRETTER.nex" > /tmp/zesarux.log 2>&1 &)
    sleep 7
    python3 ../tools/test/$t.py
    python3 ../tools/test/zrcp.py exit-emulator > /dev/null
    sleep 1
  done
fi
echo ">> Alle Tests fertig"
