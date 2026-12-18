"""Generates all graphics/data assets for the Next level."""
import numpy as np, json
from PIL import Image

W, H = 256, 192
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def vnoise(scale, seed):
    r = np.random.default_rng(seed)
    gw, gh = int(W / scale) + 3, int(H / scale) + 3
    g = r.random((gh, gw)).astype(np.float32)
    fx, fy = xx / scale, yy / scale
    x0, y0 = fx.astype(int), fy.astype(int)
    tx, ty = fx - x0, fy - y0
    tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
    a = g[y0, x0]; b = g[y0, x0 + 1]; c = g[y0 + 1, x0]; d = g[y0 + 1, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty

def fbm(scale, seed, oct=4):
    s, amp, tot = 0, 1, 0
    for i in range(oct):
        s = s + amp * vnoise(scale / 2 ** i, seed + i); tot += amp; amp *= 0.5
    return s / tot

def blur(a, r):
    k = 2 * r + 1
    p = np.pad(a, r, mode='edge')
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

n1 = fbm(24, 1); n2 = fbm(10, 20); n3 = fbm(4, 40, 3)
d = (n2 - 0.5) * 2

# ---------------- level geometry ----------------
WALL = (148, 112, 172, 168)          # x0,y0,x1,y1 (tile aligned)
LAVA_X = (96, 128)
SPX = 205                            # spider x (sprite left)
rock = np.zeros((H, W), bool)
rock |= yy < 15 + 6 * d + 3 * np.sin(xx / 9)
rock |= xx < 22 + 5 * d + 3 * np.sin(yy / 13)
rock |= xx > 230 + 4 * d
rock |= (xx < 198 + 3 * d) & (yy > 95 + 2 * d) & (yy < 113 + 2 * d)
rock |= (xx < LAVA_X[0] + 2 * d) & (yy > 168 + 2 * d)
rock |= (xx > LAVA_X[1] + 2 * d) & (yy > 168 + 2 * d)
for sx, ln, wd in [(52, 18, 5), (118, 24, 6), (150, 14, 4), (176, 20, 5), (84, 10, 3)]:
    rock |= (yy < 14 + ln * (1 - np.abs(xx - sx) / wd)) & (np.abs(xx - sx) < wd)
lava = (xx > LAVA_X[0] - 4) & (xx < LAVA_X[1] + 4) & (yy > 177 + 1.5 * np.sin(xx / 3)) & ~rock
wallm = (xx >= WALL[0]) & (xx < WALL[2]) & (yy >= WALL[1]) & (yy < WALL[3])

LANTERN = (100, 34); LAVAL = (112, 184)
def make_lights(lan_s=1.0, lava_s=1.0):
    return [(100, 34, (1.0, 0.75, 0.40), 46, 1.5 * lan_s),
            (112, 184, (1.0, 0.45, 0.12), 55, 2.2 * lava_s),
            (44, 156, (1.0, 0.95, 0.75), 20, 0.6)]
lights = make_lights()
AMB0 = np.array([0.30, 0.40, 0.48])
amb = AMB0

def lightmap(nx=None, ny=None, nzz=None, k=1.0):
    lm = np.zeros((H, W, 3)) + amb * (0.6 if nx is None else 1.0)
    if nx is not None:
        lm = lm * (0.5 + 0.5 * np.clip(ny * -0.3 + nzz, 0, 1))[..., None]
    for lx, ly, col, rad, s in lights:
        dx, dy = lx - xx, ly - yy
        dist = np.sqrt(dx ** 2 + dy ** 2) + 1e-3
        fall = s / (1 + (dist / rad) ** 2)
        lam = 1.0 if nx is None else np.clip((nx * dx + ny * dy) / dist * 0.8 + nzz * 0.5, 0, 1)
        lm += (lam * fall * k)[..., None] * np.array(col)
    return lm

def render(with_wall, lan_s=1.0, lava_s=1.0, gain=1.0, amb_k=1.0, draw_lantern=True, flash=0.0):
    global lights, amb
    lights = make_lights(lan_s, lava_s); amb = AMB0 * amb_k
    t = yy / H
    bg = np.stack([0.04 + 0.10 * t, 0.07 + 0.06 * t, 0.09 + 0.02 * t], -1)
    for i, (base, amp, col) in enumerate([(70, 26, (0.10, 0.15, 0.18)), (110, 22, (0.13, 0.14, 0.15)), (140, 16, (0.15, 0.12, 0.11))]):
        ridge = base + amp * (fbm(40, 100 + i * 7, 3)[0] - 0.5) * 2
        m = yy > ridge[None, :]
        tex = 0.85 + 0.3 * fbm(8, 200 + i, 3)
        bg = np.where(m[..., None], np.array(col) * tex[..., None], bg)
    shaft = np.clip(1 - np.abs((xx - 130 - yy * 0.28)) / 10, 0, 1) * np.clip(1 - yy / 170, 0, 1)
    bg += shaft[..., None] * np.array([0.10, 0.13, 0.13])
    bg += (np.exp(-((yy - 125) / 14) ** 2) * (0.6 + 0.4 * n1))[..., None] * np.array([0.05, 0.07, 0.07])

    h = blur(blur(rock.astype(np.float32), 3), 2) + 0.15 * n3 * rock
    gy, gx = np.gradient(h)
    nl = np.sqrt(gx ** 2 + gy ** 2 + 0.35 ** 2)
    nx, ny, nzz = -gx / nl, -gy / nl, 0.35 / nl
    alb = np.array([0.30, 0.25, 0.21]) * (0.7 + 0.6 * n3[..., None]) * (0.85 + 0.3 * n1[..., None])
    strata = np.sin(yy / 3 + n1 * 8) > 0.85
    alb = np.where(strata[..., None], alb * 0.7, alb)
    top = rock & ~np.roll(rock, 2, 0)
    topband = rock & ~np.roll(rock, 4, 0) & (n2 > 0.45)
    alb = np.where(topband[..., None], np.array([0.18, 0.26, 0.12]) * (0.8 + 0.4 * n3[..., None]), alb)
    lit = lightmap(nx, ny, nzz)
    glow = np.zeros((H, W, 3))
    for lx, ly, col, rad, s in lights:
        dist = np.sqrt((lx - xx) ** 2 + (ly - yy) ** 2)
        glow += (0.35 * s / (1 + (dist / (rad * 0.8)) ** 2) ** 1.5)[..., None] * np.array(col)
    img = bg * 0.95 * (0.55 + 0.45 * amb_k) + glow * 0.32
    rockcol = alb * lit
    rockcol = np.where((top & (n3 > 0.3))[..., None], rockcol * 1.35, rockcol)

    # decorative mine beams in lower left area (behind everything)
    lm = lightmap(k=0.6)
    for (x0, y0, x1, y1) in [(58, 113, 63, 168), (86, 113, 91, 168), (54, 112, 95, 116)]:
        m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        grain = 0.85 + 0.3 * vnoise(2, int(x0 * 7 + y0))
        c = np.array((0.40, 0.27, 0.16)) * grain[..., None] * lm
        img = np.where(m[..., None], c, img)
        mh = m & (xx < x0 + 1)
        img = np.where(mh[..., None], c * 1.4, img)
    # spider thread
    thr = (np.abs(xx - (SPX + 8)) < 0.5) & (yy > 10)
    img = np.where(thr[..., None], img * 0.4 + 0.6 * np.array([0.5, 0.53, 0.53]), img)
    img = np.where(rock[..., None], rockcol, img)

    if with_wall:
        bx = xx - WALL[0]; by = yy - WALL[1]
        row = (by // 7).astype(int)
        mortar = ((by % 7) < 1) | (((bx + (row % 2) * 6) % 12) < 1)
        brick = np.array([0.36, 0.28, 0.24]) * (0.8 + 0.4 * n3[..., None])
        brick = np.where(mortar[..., None], np.array([0.12, 0.10, 0.09]), brick)
        crack = (np.abs(xx - (160 + 4 * np.sin(yy / 6))) < 0.7) & (yy > 125) & (yy < 160)
        brick = np.where(crack[..., None], 0.05, brick)
        img = np.where(wallm[..., None], brick * lightmap(k=0.9), img)

    lt = fbm(5, 77, 3)
    lavacol = np.stack([0.85 + 0.15 * lt, 0.15 + 0.75 * lt ** 2, 0.02 + 0.3 * lt ** 4], -1)
    lavacol = np.where((lt < 0.38)[..., None], np.array([0.25, 0.07, 0.03]), lavacol)
    surf = lava & ~np.roll(lava, 1, 0)
    lavacol = np.where(surf[..., None], np.array([1.0, 0.9, 0.5]), lavacol)
    img = np.where(lava[..., None], np.clip(lavacol * (0.7 + 0.3 * lava_s), 0, 1), img)

    # lantern (static decoration)
    lan = ["..aa..", ".a..a.", "bbbbbb", "bcddcb", "bdeedb", "bdeedb", "bcddcb", "bbbbbb"]
    lp = {'a': (0.25, 0.22, 0.20), 'b': (0.22, 0.18, 0.15), 'c': (1.0, 0.70, 0.30), 'd': (1.0, 0.85, 0.50), 'e': (1.0, 1.0, 0.85)}
    if draw_lantern:
        for y in range(12, 28):
            img[y, 100] = img[y, 100] * 0.4 + 0.6 * np.array([0.3, 0.25, 0.2])
        for j, ln in enumerate(lan):
            for i, ch in enumerate(ln):
                if ch in lp:
                    img[28 + j, 97 + i] = np.array(lp[ch]) * (0.6 + 0.4 * min(lan_s, 1.2)) if ch in 'cde' else lp[ch]
    rng = np.random.default_rng(7)
    for _ in range(40):
        px, py = rng.integers(30, 225), rng.integers(20, 170)
        if not rock[py, px] and not wallm[py, px]:
            img[py, px] = img[py, px] * 0.5 + np.array([0.55, 0.48, 0.38]) * (0.5 + 0.5 * glow[py, px].mean())
    return img * gain + flash

bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5
dith = np.tile(bayer, (H // 4, W // 4))[..., None]
def quant(img):
    img = np.clip(img, 0, 1) ** (1 / 1.18)
    return np.clip(np.floor(img * 7 + 0.5 + dith * 0.5), 0, 7).astype(int)   # RGB333

def gq(img):   # continuous quantiser value (gamma space, 0..7)
    return np.clip(img, 0, 1) ** (1 / 1.18) * 7
def c8(c): return (c[0] << 5) | (c[1] << 2) | (c[2] >> 1)

# Lichtzonen: Laterne (Bit0), Lava-Umgebung (Bit1), Lava selbst (Bit2)
dlan = np.hypot(xx - LANTERN[0], yy - LANTERN[1]); dlav = np.hypot(xx - LAVAL[0], yy - LAVAL[1])
lanband = np.digitize(dlan, [28, 50, 78])          # 0..3 (3 = ausserhalb)
lavband = np.digitize(dlav, [40, 85])               # 0..2
group = lanband + 4 * lavband + 12 * (rock.astype(int) + 2 * wallm.astype(int) + 4 * lava.astype(int))

scenes = {'wall': dict(with_wall=True), 'nowall': dict(with_wall=False), 'nolan': dict(with_wall=True, draw_lantern=False)}
VARIANTS = []
for f in [0.5, 0.8, 1.15, 1.55]:          # 0..15: Laternen-Flackern x Lava-Puls
    for p in [0.8, 1.0, 1.2, 1.0]:
        VARIANTS.append(dict(lan_s=f, lava_s=p))
VARIANTS = [dict(lan_s=v['lan_s'], lava_s=v['lava_s']) for v in VARIANTS]
VARIANTS.append(dict(gain=1.35, flash=np.array([0.16, 0.10, 0.04])))                       # 16: Explosionsblitz
for p in [0.8, 1.0, 1.2, 1.0]:                                    # 17..20: Licht aus
    VARIANTS.append(dict(lan_s=0.0, lava_s=p, amb_k=0.55))

base = {k: render(**v) for k, v in scenes.items()}
qbase = {k: quant(v) for k, v in base.items()}
keys = {}
idxmap = {}
for k in scenes:
    q = qbase[k]
    kk = np.stack([group, q[..., 0], q[..., 1], q[..., 2]], -1).reshape(-1, 4)
    ids = np.zeros(len(kk), np.int32)
    for n, t in enumerate(map(tuple, kk)):
        if t not in keys: keys[t] = len(keys)
        ids[n] = keys[t]
    idxmap[k] = ids.reshape(H, W)
NUMCOL = len(keys)
print("Palette-Einträge:", NUMCOL)
assert NUMCOL <= 256
basecol = np.zeros((NUMCOL, 3))
for t, i in keys.items(): basecol[i] = t[1:]

allpals = bytearray()
def lum(img): return gq(img).mean(-1)
for vi, var in enumerate(VARIANTS):
    acc_v = np.zeros(NUMCOL); acc_0 = np.zeros(NUMCOL)
    for k, sc in scenes.items():
        ids = idxmap[k].ravel()
        acc_v += np.bincount(ids, weights=lum(render(**sc, **var)).ravel(), minlength=NUMCOL)
        acc_0 += np.bincount(ids, weights=lum(base[k]).ravel(), minlength=NUMCOL)
    ratio = np.clip((acc_v + 0.05) / (acc_0 + 0.05), 0.15, 3.0)
    col = basecol * ratio[:, None]
    if 'flash' in var: col = col + np.array([1.2, 0.8, 0.3])
    col = np.clip(np.round(col), 0, 7).astype(int)
    for c in col:
        c = list(c)
        if c8(c) == 0xE3: c[1] = 1
        allpals += bytes([c8(c), c[2] & 1])
NUMPAL = len(VARIANTS)
pal = allpals[(1 * 4 + 1) * 2 * NUMCOL:(1 * 4 + 2) * 2 * NUMCOL]   # Startpalette: Flackern 1, Lava 1.0
ia, ib, ic = idxmap['wall'].astype(np.uint8), idxmap['nowall'].astype(np.uint8), idxmap['nolan'].astype(np.uint8)
qa = qbase['wall']
x0, y0, x1, y1 = WALL
patch_wall = ia[y0:y1, x0:x1].tobytes()
patch_nowall = ib[y0:y1, x0:x1].tobytes()
LANBOX = (96, 10, 104, 37)
patch_lan = ia[LANBOX[1]:LANBOX[3], LANBOX[0]:LANBOX[2]].tobytes()
patch_nolan = ic[LANBOX[1]:LANBOX[3], LANBOX[0]:LANBOX[2]].tobytes()
open("palettes.bin", "wb").write(bytes(allpals))
open("patch_lan.bin", "wb").write(patch_lan)
open("patch_nolan.bin", "wb").write(patch_nolan)
# Vorschau aller Paletten-Varianten (Debug)
for vi in (0, 15, 16, 18):
    p = np.frombuffer(bytes(allpals[vi * 2 * NUMCOL:(vi + 1) * 2 * NUMCOL]), np.uint8).reshape(-1, 2)
    rgb = np.stack([(p[:, 0].astype(int) >> 5) & 7, (p[:, 0] >> 2) & 7, ((p[:, 0] & 3) << 1) | p[:, 1]], -1) * 255 // 7
    Image.fromarray(rgb[ia].astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST).save(f"pal_preview_{vi}.png")

# preview of background
prev = (qa * 255 // 7).astype(np.uint8)
Image.fromarray(prev).resize((W * 3, H * 3), Image.NEAREST).save("bg_preview.png")

# ---------------- collision map 64x48, 4x4 tiles ----------------
cmap = np.zeros((48, 64), np.uint8)
for r in range(48):
    for c in range(64):
        blk = rock[r * 4:r * 4 + 4, c * 4:c * 4 + 4]
        lv = lava[r * 4:r * 4 + 4, c * 4:c * 4 + 4]
        if blk.mean() >= 0.5: cmap[r, c] = 1
        elif lv.mean() > 0.2: cmap[r, c] = 2
cmap[y0 // 4:y1 // 4, x0 // 4:x1 // 4] = 1
cmap[0, :] = 1; cmap[:, 0] = 1; cmap[:, 63] = 1
# lava bottom rows become lava (no floor under the pit)
WALLT = (x0 // 4, y0 // 4, x1 // 4, y1 // 4)

# miner position: on floor at x 34..49
fx = 34
ftop = min(int(np.argmax(cmap[30:, c] == 1)) + 30 for c in range(fx // 4, (fx + 16) // 4))
MY = ftop * 4 - 16
print("miner y", MY, "wall tiles", WALLT)

# ---------------- sprites (RGB332 indices, 0xE3 transparent) ----------------
def rgb332(c):
    r, g, b = [max(0, min(255, int(v * 255))) for v in c]
    v = (r >> 5) << 5 | (g >> 5) << 2 | (b >> 6)
    return 0xE2 if v == 0xE3 else v

def spr(art, pal):
    assert len(art) == 16, art
    out = bytearray()
    for ln in art:
        ln = ln.ljust(16, '.')
        assert len(ln) == 16, ln
        for ch in ln:
            out.append(rgb332(pal[ch]) if ch in pal else 0xE3)
    return out

heropal = {
    'a': (0.30, 0.30, 0.30), 'b': (0.70, 0.68, 0.62), 'c': (0.10, 0.22, 0.32), 'd': (0.55, 0.85, 1.0),
    'e': (0.75, 0.35, 0.12), 'f': (0.45, 0.20, 0.08), 'k': (0.95, 0.75, 0.30), 'g': (0.25, 0.26, 0.30),
    'h': (0.50, 0.52, 0.56), 'i': (0.80, 0.82, 0.84), 'j': (0.30, 0.30, 0.32), 'l': (0.60, 0.60, 0.65),
    'm': (0.30, 0.22, 0.15), 'n': (0.20, 0.24, 0.40), 'o': (0.12, 0.14, 0.25), 'p': (0.25, 0.18, 0.12),
    'q': (1.0, 0.80, 0.25), 'r': (1.0, 1.0, 0.75), 's': (1.0, 0.45, 0.10)}
hero_top = [
    "......aabba.....",
    ".....abbbbba....",
    "....abbcccbba...",
    "....abccddcba...",
    "....abbcccbba...",
    ".....abbbbba....",
    "..gghheeeeef....",
    "..ghhieeeeeef...",
    "..ghhieekkeefll.",
    "..ghhieeeeeef.ll",
    "..ghhimmmmmm....",
    "..ghh.eeeeee....",
]
hero_idle = hero_top + ["...jj.nnoonn....", "...jj.nn..nn....", "......nn..nn....", "......pp..pp...."]
hero_fly = hero_top + ["...jj.nnoonn....", "...qq.nn..nn....", "...rq.nn..nn....", "...sq.pp..pp...."]

spal = {'l': (0.16, 0.12, 0.12), 'b': (0.30, 0.22, 0.24), 'c': (0.60, 0.48, 0.42), 'e': (1.0, 0.25, 0.10), 'w': (0.55, 0.58, 0.58)}
spider_a = ["........w.......", "........w.......", "........w.......", "........w.......",
            "...l....w....l..", "....l..bbb..l...", ".....lbbcbbl....", "..llllbbbbbllll.",
            "....l.bebeb.l...", "...l..bbbbb..l..", "..l....bbb....l.", ".l...........l..",
            "................", "................", "................", "................"]
spider_b = ["........w.......", "........w.......", "........w.......", "........w.......",
            "................", "..l.l..bbb..l.l.", "...l.lbbcbbl.l..", "..llllbbbbbllll.",
            "...l..bebeb..l..", "..l...bbbbb...l.", ".l.....bbb.....l", "................",
            "................", "................", "................", "................"]

mpal = {'a': (0.55, 0.45, 0.15), 'b': (0.85, 0.70, 0.25), 'c': (1.0, 1.0, 0.85), 'd': (0.80, 0.58, 0.42),
        'e': (0.20, 0.13, 0.10), 'f': (0.80, 0.58, 0.42), 'g': (0.22, 0.32, 0.55), 'h': (0.40, 0.52, 0.75),
        'i': (0.35, 0.28, 0.20), 'j': (0.15, 0.12, 0.10), 'r': (0.85, 0.20, 0.15)}
miner_body = [
    ".....aaaa.......", "....abbbcb......", "....aaaaaaa.....", ".....dddd.......", ".....dedd.......",
    ".....dddd.......", "....grrrrg......", "...ghhgggg......", "...ghggggg......", "...ghggggg......",
    "....iiiiii......", "....ii..ii......", "....ii..ii......", "....jj..jj......", "...jjj..jjj.....", "................"]
miner_a = [r for r in miner_body]
miner_a[3] = ".....dddd..ff..."; miner_a[4] = ".....dedd.ff...."; miner_a[5] = ".....dddd.f....."; miner_a[6] = "....grrrrgf....."
miner_b = [r for r in miner_body]
miner_b[6] = "....grrrrgff...."; miner_b[7] = "...ghhggggff...."; miner_b[8] = "...ghggggg.ff..."

lpal = {'a': (1.0, 0.25, 0.15), 'b': (1.0, 0.85, 0.45), 'c': (1.0, 1.0, 1.0)}
laser = ["................"] * 6 + ["aaaaaaaaaaaaaaaa", "bbbbbbbbbbbbbbbb", "cbcbcbcbcbcbcbcb", "aaaaaaaaaaaaaaaa"] + ["................"] * 6

dpal = {'r': (0.80, 0.15, 0.10), 'R': (1.0, 0.40, 0.30), 'f': (0.50, 0.45, 0.40), 's': (1.0, 1.0, 0.6), 'o': (1.0, 0.6, 0.1)}
dyn_base = ["................"] * 8 + [
    "........f.......", ".......f........", "......rRr.......", "......rRr.......",
    "......rRr.......", "......rRr.......", "......rRr.......", "......rrr......."]
dyn_a = list(dyn_base); dyn_a[6] = ".........s......"; dyn_a[7] = "........o......."
dyn_b = list(dyn_base); dyn_b[6] = "........o.s....."; dyn_b[7] = ".........s......"

epal = {'a': (1.0, 1.0, 0.8), 'b': (1.0, 0.85, 0.3), 'c': (1.0, 0.5, 0.1), 'd': (0.7, 0.2, 0.05), 'e': (0.35, 0.3, 0.28)}
def blob(rs):
    out = []
    for y in range(16):
        ln = ""
        for x in range(16):
            r = np.hypot(x - 7.5, y - 7.5) + 1.2 * np.sin(x * 1.7 + y * 2.3 + rs)
            ln += "a" if r < 2.5 else "b" if r < 4.2 else "c" if r < 5.8 else "d" if r < 7 else "e" if r < 7.8 and (x + y + int(rs)) % 2 else "."
        out.append(ln)
    return out
expl_a = blob(0.0); expl_b = blob(2.0)

kpal = {'k': (0.0, 0.0, 0.0)}
shadow_big = ["................", "....k.k.k.k.k...", "..k.k.k.k.k.k.k.", "...k.k.k.k.k.k..", "....k.k.k.k.k..."] + ["................"] * 11
shadow_small = ["................", "................", ".....k.k.k.k....", "......k.k.k....."] + ["................"] * 12
patterns = [spr(hero_idle, heropal), spr(hero_fly, heropal), spr(spider_a, spal), spr(spider_b, spal),
            spr(miner_a, mpal), spr(miner_b, mpal), spr(laser, lpal), spr(dyn_a, dpal), spr(dyn_b, dpal),
            spr(expl_a, epal), spr(expl_b, epal), spr(shadow_big, kpal), spr(shadow_small, kpal)]

# ---- Lichtkegel-Masken für die Dunkelheit (ULA, 1 = dunkel), 72x72, 4 Verschiebungen à 2 Pixel ----
masks = bytearray()
for sft in range(4):
    for r in range(72):
        bits = []
        for c in range(80):
            x = c - 2 * sft
            d = np.hypot(x - 35.5, r - 35.5)
            if x < 0 or x >= 72: dark = 1
            elif d < 24: dark = 0
            elif d < 30: dark = 1 if (x + r) % 4 == 0 else 0
            elif d < 34: dark = 1 if (x + r) % 2 == 0 else 0
            elif d < 36: dark = 0 if (x % 2 == 0 and r % 2 == 0) else 1
            else: dark = 1
            bits.append(dark)
        for b in range(10):
            v = 0
            for k in range(8): v |= bits[b * 8 + k] << (7 - k)
            masks.append(v)
open("masks.bin", "wb").write(bytes(masks))
sprdata = b"".join(patterns)

# ---------------- font (bold 5x7 in 8x8) ----------------
G = {
 'A': [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
 'B': ["#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "],
 'C': [" ### ", "#   #", "#    ", "#    ", "#    ", "#   #", " ### "],
 'D': ["#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "],
 'E': ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
 'F': ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "],
 'G': [" ### ", "#   #", "#    ", "# ###", "#   #", "#   #", " ####"],
 'H': ["#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
 'I': [" ### ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
 'J': ["  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "],
 'K': ["#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"],
 'L': ["#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"],
 'M': ["#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"],
 'N': ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
 'O': [" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
 'P': ["#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "],
 'Q': [" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"],
 'R': ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
 'S': [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
 'T': ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "],
 'U': ["#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "],
 'V': ["#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "],
 'W': ["#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"],
 'X': ["#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"],
 'Y': ["#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "],
 'Z': ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
 '1': ["  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "],
 '!': ["  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "],
 '.': ["     ", "     ", "     ", "     ", "     ", "     ", "  #  "],
 '/': ["    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "],
 ':': ["     ", "  #  ", "     ", "     ", "     ", "  #  ", "     "],
 '-': ["     ", "     ", "     ", "#### ", "     ", "     ", "     "],
}
font = bytearray(59 * 8)
for ch, rows in G.items():
    base = (ord(ch) - 32) * 8
    for i, r in enumerate(rows):
        v = 0
        for j, p in enumerate(r):
            if p == '#': v |= 0x40 >> j
        font[base + i] = v | (v >> 1)

open("l2_image.bin", "wb").write(ia.tobytes())
open("l2_pal.bin", "wb").write(bytes(pal))
open("patch_wall.bin", "wb").write(patch_wall)
open("patch_nowall.bin", "wb").write(patch_nowall)
open("cmap.bin", "wb").write(cmap.tobytes())
open("sprites.bin", "wb").write(sprdata)
open("font.bin", "wb").write(bytes(font))
json.dump({"NUMCOL": NUMCOL, "NUMPAL": NUMPAL, "LANX": LANBOX[0], "LANY0": LANBOX[1], "LANY1": LANBOX[3], "LANW": LANBOX[2] - LANBOX[0], "NUMPAT": len(patterns), "MY": MY, "MX": fx, "SPX": SPX,
           "WALLX": x0, "WALLY0": y0, "WALLY1": y1, "WALLW": x1 - x0,
           "WT_C0": WALLT[0], "WT_R0": WALLT[1], "WT_W": WALLT[2] - WALLT[0], "WT_H": WALLT[3] - WALLT[1]},
          open("consts.json", "w"), indent=1)
# collision debug image
dbg = np.zeros((48, 64, 3), np.uint8); dbg[cmap == 1] = (200, 200, 200); dbg[cmap == 2] = (255, 80, 0)
Image.fromarray(dbg).resize((256 * 2, 192 * 2), Image.NEAREST).save("cmap_preview.png")
