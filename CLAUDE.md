# Höhlenretter – Hinweise für Claude

Plattformspiel für den ZX Spectrum Next in Z80-Assembler (`src/game.asm`). Antworten auf Deutsch, einfach und ohne Fachjargon erklärt.

## Bauen und Testen
- `./build.sh` → `HOEHLENRETTER.nex` (Zwischendateien in `build/`, gitignored). Kein externer Assembler nötig: `tools/asm.py`.
- `./test.sh` muss mit „Alle Tests fertig“ enden; der Bot muss „WIN“ erreichen und „wall destroyed“ loggen.
- Für ZEsarUX einmalig `./tools/setup_ubuntu.sh`, dann `./test.sh --zesarux` (Screenshots landen in `build/`).
- Nach jeder Änderung bauen und beide Testebenen laufen lassen.

## Wichtige Details
- `tools/asm.py` kann nur eine Teilmenge des Z80: kein IX/IY, keine Z80N-Befehle (NextRegs über Port `$243B/$253B`, Routine `nreg`).
  `jr` hat ±127 Byte Reichweite – bei Fehler `jp` verwenden. Lokale Labels mit `.name`, eine Anweisung pro Zeile.
- `tools/emu.py` emuliert nur, was das Spiel braucht. Neue Befehle oder Ports dort ergänzen, sonst bricht der Test ab.
- Layer-Reihenfolge U-S-L (NextReg `$15` = `$11`): ULA liegt oben, ULA-Papier (Palette 16/24) ist `$E3` = transparent.
- Palettenindex im Bild = (Lichtzone, Grundfarbe). Paletten für alle Lichtzustände in `palettes.bin` (Bank 5, `$5B00`, max. bis `$7FFF`).
  Reihenfolge: 0–15 = Flackern×4 + Lava-Puls, 16 = Blitz, 17–20 = Licht aus + Lava-Puls.
- Bank 2 (`$8000–$BFFF`) ist fast voll (Code + Daten bis ca. `$B3F0`).
- Sprite-Slots: 1 Spinne, 2 Bergmann, 3/4 Laser, 5 Dynamit, 6 Explosion (2×), 7 Schatten, 10 Held.
- ZEsarUX-Tonaufnahme (`--aofile x.raw`) ist 8 Bit vorzeichenbehaftet, 15600 Hz, mono und sehr leise.
