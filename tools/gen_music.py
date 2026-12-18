"""Erzeugt Notentabelle + Musikdaten (64 Schritte, 16tel) für den AY-Chip."""
AY_CLOCK = 1773400
names = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def midi(n):
    if n in ('.', None): return None
    return 12 * (int(n[-1]) + 1) + names[n[:-1]]

# Melodie (A-Moll, düster, sparsam) – 4 Takte à 16 Schritte
mel = """
E5 . . C5 . . A4 . B4 . C5 . . . . .
A4 . . C5 . . F5 . . . E5 . C5 . . .
D5 . . F5 . . A5 . G5 . F5 . E5 . D5 .
B4 . . E5 . . G#4 . . . B4 . . . . .
E5 . . C5 . . A4 . B4 . C5 . D5 . E5 .
F5 . . E5 . . C5 . A4 . . . C5 . . .
D5 . F5 . A5 . . . G5 . F5 . D5 . . .
E5 . . . G#4 . . . B4 . . . A4 . . .
""".split()
# Bass: Am | F | Dm | E  (zweimal)
def bar(root, fifth):
    return [root, '.', '.', '.', root[:-1] + str(int(root[-1]) + 1), '.', root, '.', fifth, '.', '.', '.', root, '.', fifth, '.']
bas = (bar('A2', 'E3') + bar('F2', 'C3') + bar('D2', 'A2') + bar('E2', 'B2')) * 2
assert len(mel) == 128 and len(bas) == 128, (len(mel), len(bas))

jingle = ['C5', 'E5', 'G5', 'C6', 'G5', 'C6', 'E6', 'E6']   # Siegesfanfare

used = sorted({midi(n) for n in mel + bas + jingle if midi(n) is not None})
idx = {m: i + 1 for i, m in enumerate(used)}
def period(m):
    f = 440 * 2 ** ((m - 69) / 12)
    return round(AY_CLOCK / (16 * f))
lines = ["notetab:  dw 0," + ",".join(str(period(m)) for m in used)]
lines.append("mel:      db " + ",".join(str(idx[midi(n)] if midi(n) else 0) for n in mel))
lines.append("bas:      db " + ",".join(str(idx[midi(n)] if midi(n) else 0) for n in bas))
lines.append("jingle:   db " + ",".join(str(idx[midi(n)]) for n in jingle))
open("music.inc", "w").write("\n".join(lines) + "\n")
print(len(used), "Noten;", [period(m) for m in used])
