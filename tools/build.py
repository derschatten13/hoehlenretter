"""Assembliert src/game.asm mit dem eigenen Assembler und schreibt HOEHLENRETTER.nex.
Wird von build.sh im Ordner build/ aufgerufen (dort liegen die erzeugten Grafik-/Musikdaten)."""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from asm import Assembler, write_nex

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
c = json.load(open("consts.json"))
src = "".join(f"{k} equ {v}\n" for k, v in c.items()) + \
    open(os.path.join(ROOT, "src", "game.asm"), encoding="utf-8").read().replace(";@MUSIC", open("music.inc").read())
img = open("l2_image.bin", "rb").read()
names = ["font.bin", "patch_wall.bin", "patch_nowall.bin", "sprites.bin", "cmap.bin",
         "palettes.bin", "patch_lan.bin", "patch_nolan.bin", "masks.bin"]
bins = {n: open(n, "rb").read() for n in names}
bins["l2a"], bins["l2b"], bins["l2c"] = img[:16384], img[16384:32768], img[32768:]
a = Assembler()
banks = a.assemble(src, bins)
print("Code+Daten bis 0x%04X (Grenze 0xC000)" % a.labels["code_end"])
assert a.labels["code_end"] <= 0xC000
assert 0x5B00 + len(bins["palettes.bin"]) <= 0x8000
write_nex("HOEHLENRETTER.nex", banks, sp=0xFDF0, pc=a.labels["start"], entry_bank=0)
json.dump({k: v for k, v in a.labels.items() if "__" not in k}, open("labels.json", "w"), indent=0)
shutil.copy("HOEHLENRETTER.nex", os.path.join(ROOT, "HOEHLENRETTER.nex"))
print("Fertig: HOEHLENRETTER.nex")
