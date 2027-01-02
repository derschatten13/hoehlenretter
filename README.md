![Höhlenretter](.github/banner.svg)

# Höhlenretter

[![Bauen und Testen](https://github.com/derschatten13/hoehlenretter/actions/workflows/build.yml/badge.svg)](https://github.com/derschatten13/hoehlenretter/actions/workflows/build.yml)

Ein Plattformspiel für den **ZX Spectrum Next** – eine Hommage an H.E.R.O. (1984), mit eigenem Level-Aufbau und eigener Grafik.

![Screenshots aus ZEsarUX](preview/ZEsarUX-Test.png)

## Starten

`HOEHLENRETTER.nex` auf die SD-Karte kopieren und im Browser des Next starten – oder im Emulator:

```
zesarux --machine TBBlue HOEHLENRETTER.nex
```

## Steuerung

**Steuerung:** Q = Jetpack-Schub, O/P = links/rechts, Leertaste = Laser, A = Dynamit (Kempston-Joystick geht auch).

**Ziel:** Spinne im Schacht abschießen, hinunterfliegen, die Ziegelmauer sprengen, über die Lava fliegen und den Bergmann retten.
Wer die Laterne trifft oder berührt, löscht das Licht – dann sieht man nur noch den Lichtkegel um den Helden.

## Technik

- **Grafik:** Layer 2, 256×192, eigene 9-Bit-Palette; Hardware-Sprites für Held, Spinne, Bergmann, Laser, Dynamit, Explosion und Schatten.
- **Licht:** 21 vorberechnete Paletten (Laternen-Flackern × Lava-Puls, Explosionsblitz, Licht aus). Pro Frame wird die passende geladen.
  Die Dunkelheit ist die ULA-Ebene über allem (Papier transparent); der Lichtkegel um den Helden wird jedes Frame neu ausgeschnitten.
- **Sound:** AY-Chip 1 – Kanal A Melodie, B Bass, C Geräusche (Jetpack, Laser, Zündschnur, Explosion, Tod, Fanfare).
- **Kollision:** 64×48-Kachelkarte (4×4 Pixel) in Bank 0 ab `$E000`.
- **Speicher:** Code + Daten in Bank 2 (`$8000`), Paletten in Bank 5 (`$5B00`), Layer-2-Bild in Bank 9–11, IM2-Vektortabelle bei `$FE00`.

Assembliert wird mit einem kleinen eigenen Z80-Assembler in Python (`tools/asm.py`), der auch die .nex-Datei schreibt.

## Dateien

| Datei | Inhalt |
|---|---|
| `src/game.asm` | das komplette Spiel in Z80-Assembler |
| `tools/gen_assets.py` | Hintergrund, Lichtvarianten/Paletten, Kollisionskarte, Sprites, Schrift, Lichtkegel-Masken |
| `tools/gen_music.py` | Notentabelle, Melodie, Bass, Fanfare |
| `tools/asm.py` | Z80-Assembler + NEX-Schreiber |
| `tools/build.py` | setzt alles zusammen |
| `tools/emu.py` | kleiner Next-Emulator in Python für die schnellen Tests |
| `tools/test/` | Testbots (eigener Emulator und ZEsarUX über dessen Fernsteuerung) |
| `preview/` | Screenshots und Hörprobe aus ZEsarUX |

## Selbst bauen

```
./build.sh                    # erzeugt HOEHLENRETTER.nex (braucht python3, Pillow, numpy)
./test.sh                     # Durchspielen, Tod/Neustart, Licht aus – im eigenen Python-Emulator
./tools/setup_ubuntu.sh       # baut ZEsarUX (einmalig)
./test.sh --zesarux           # zusätzlich im echten Next-Emulator ZEsarUX
```

Bei jedem Hochladen baut und testet GitHub Actions das Spiel automatisch (eigener Emulator); die fertige .nex liegt dort als Download.

## Stand

Getestet in ZEsarUX und im eigenen Emulator, noch nicht auf einem echten Spectrum Next.

## Lizenz

MIT-Lizenz, siehe [LICENSE](LICENSE).

H.E.R.O. ist eine Marke von Activision. Dieses Projekt ist eine nicht-kommerzielle Hommage mit eigenem Level-Aufbau,
eigener Grafik, eigener Musik und eigenem Code und steht in keiner Verbindung zu Activision.
