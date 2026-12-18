"""Small ZX Spectrum Next test emulator: Z80 core + MMU, Layer 2, sprites, ULA, palettes, keyboard.
Only meant to verify the game; not cycle accurate."""
import numpy as np
from PIL import Image

SF, ZF, HF, PF, NF, CF = 0x80, 0x40, 0x10, 0x04, 0x02, 0x01
PARITY = [0] * 256
for i in range(256):
    PARITY[i] = PF if bin(i).count('1') % 2 == 0 else 0

KEYROWS = {0xFE: ['shift', 'z', 'x', 'c', 'v'], 0xFD: ['a', 's', 'd', 'f', 'g'], 0xFB: ['q', 'w', 'e', 'r', 't'],
           0xF7: ['1', '2', '3', '4', '5'], 0xEF: ['0', '9', '8', '7', '6'], 0xDF: ['p', 'o', 'i', 'u', 'y'],
           0xBF: ['enter', 'l', 'k', 'j', 'h'], 0x7F: ['space', 'sym', 'm', 'n', 'b']}


def rgb9_to_rgb(v):
    r, g, b = (v >> 6) & 7, (v >> 3) & 7, v & 7
    return (r * 255 // 7, g * 255 // 7, b * 255 // 7)


class Next:
    def __init__(self):
        self.pages = [bytearray(8192) for _ in range(224)]
        self.mmu = [None, None, 10, 11, 4, 5, 0, 1]
        self.a = self.f = self.b = self.c = self.d = self.e = self.h = self.l = 0
        self.sp = 0xFFFF; self.pc = 0; self.i = 0; self.iff = 0; self.im = 0
        self.nr = [0] * 256; self.nr[0x14] = 0xE3; self.nr[0x4B] = 0xE3; self.nr[0x12] = 8
        self.nrsel = 0; self.border = 0; self.l2ctrl = 0
        self.pal = {'ula': [0] * 256, 'l2': [0] * 256, 'spr': [0] * 256}
        for i in range(256):
            v8 = i
            v9 = (v8 << 1) | (1 if v8 & 3 else 0)
            self.pal['l2'][i] = v9; self.pal['spr'][i] = v9
        spec = [0, 2, 192, 194, 24, 26, 216, 218]   # rough 8-bit ULA colours (B,R,M,G,C,Y,W)
        specb = [0, 3, 224, 231, 28, 31, 252, 255]
        for k in range(8):
            for base, tab in ((0, spec), (8, specb), (16, spec), (24, specb)):
                self.pal['ula'][base + k] = (tab[k] << 1) | (1 if tab[k] & 3 else 0)
        self.palphase = 0
        self.sprsel = 0; self.sprbyte = 0; self.pataddr = 0
        self.sattr = [[0] * 5 for _ in range(128)]
        self.patterns = bytearray(16384)
        self.keys = set(); self.kempston = 0
        self.icount = 0; self.frame = 0; self.halted = False

    # ---------------- memory ----------------
    def rd(self, a):
        a &= 0xFFFF
        p = self.mmu[a >> 13]
        return 0xFF if p is None else self.pages[p][a & 0x1FFF]

    def wr(self, a, v):
        a &= 0xFFFF
        p = self.mmu[a >> 13]
        if p is None:
            raise RuntimeError(f"write to ROM {a:04x} pc={self.pc:04x}")
        self.pages[p][a & 0x1FFF] = v & 255

    def rd16(self, a): return self.rd(a) | self.rd(a + 1) << 8
    def wr16(self, a, v): self.wr(a, v & 255); self.wr(a + 1, (v >> 8) & 255)
    def fetch(self):
        v = self.rd(self.pc); self.pc = (self.pc + 1) & 0xFFFF; return v
    def fetch16(self):
        v = self.rd16(self.pc); self.pc = (self.pc + 2) & 0xFFFF; return v
    def push(self, v): self.sp = (self.sp - 2) & 0xFFFF; self.wr16(self.sp, v)
    def pop(self):
        v = self.rd16(self.sp); self.sp = (self.sp + 2) & 0xFFFF; return v

    def load_nex(self, path):
        data = open(path, 'rb').read()
        assert data[:4] == b'Next'
        present = [b for b in range(112) if data[18 + b]]
        order = [5, 2, 0, 1, 3, 4] + list(range(6, 112))
        pos = 512
        for b in order:
            if b in present:
                blk = data[pos:pos + 16384]; pos += 16384
                self.pages[2 * b][:] = blk[:8192]; self.pages[2 * b + 1][:] = blk[8192:]
        self.sp = data[12] | data[13] << 8
        self.pc = data[14] | data[15] << 8
        eb = data[139]
        self.mmu[6], self.mmu[7] = 2 * eb, 2 * eb + 1
        assert pos == len(data), (pos, len(data))

    # ---------------- registers ----------------
    def getr(self, r):
        return (self.b, self.c, self.d, self.e, self.h, self.l, None, self.a)[r] if r != 6 else self.rd(self.hl)
    def setr(self, r, v):
        v &= 255
        if r == 0: self.b = v
        elif r == 1: self.c = v
        elif r == 2: self.d = v
        elif r == 3: self.e = v
        elif r == 4: self.h = v
        elif r == 5: self.l = v
        elif r == 6: self.wr(self.hl, v)
        else: self.a = v
    @property
    def hl(self): return self.h << 8 | self.l
    @hl.setter
    def hl(self, v): self.h, self.l = (v >> 8) & 255, v & 255
    @property
    def bc(self): return self.b << 8 | self.c
    @bc.setter
    def bc(self, v): self.b, self.c = (v >> 8) & 255, v & 255
    @property
    def de(self): return self.d << 8 | self.e
    @de.setter
    def de(self, v): self.d, self.e = (v >> 8) & 255, v & 255
    def getrr(self, i): return (self.bc, self.de, self.hl, self.sp)[i]
    def setrr(self, i, v):
        v &= 0xFFFF
        if i == 0: self.bc = v
        elif i == 1: self.de = v
        elif i == 2: self.hl = v
        else: self.sp = v

    def cond(self, cc):
        f = self.f
        return [not f & ZF, bool(f & ZF), not f & CF, bool(f & CF), not f & PF, bool(f & PF), not f & SF, bool(f & SF)][cc]

    def alu(self, op, v):
        a = self.a
        if op in (0, 1):   # add/adc
            c = (self.f & CF) if op == 1 else 0
            r = a + v + c
            f = (r & 0x80) | (ZF if r & 255 == 0 else 0) | (HF if (a & 15) + (v & 15) + c > 15 else 0)
            f |= PF if ((a ^ ~v) & (a ^ r) & 0x80) else 0
            f |= CF if r > 255 else 0
            self.a = r & 255; self.f = f
        elif op in (2, 3, 7):  # sub/sbc/cp
            c = (self.f & CF) if op == 3 else 0
            r = a - v - c
            f = (r & 0x80) | (ZF if r & 255 == 0 else 0) | NF | (HF if (a & 15) - (v & 15) - c < 0 else 0)
            f |= PF if ((a ^ v) & (a ^ r) & 0x80) else 0
            f |= CF if r < 0 else 0
            self.f = f
            if op != 7: self.a = r & 255
        else:
            r = a & v if op == 4 else a ^ v if op == 5 else a | v
            self.a = r
            self.f = (r & 0x80) | (ZF if r == 0 else 0) | PARITY[r] | (HF if op == 4 else 0)

    # ---------------- ports ----------------
    def port_in(self, port):
        lo = port & 255
        if lo == 0xFE:
            hi = port >> 8; v = 0x1F
            for row, names in KEYROWS.items():
                if not hi & (~row & 255):
                    continue
            for row, names in KEYROWS.items():
                if (hi | row) == row or (~hi & ~row & 255) != (~row & 255):
                    pass
            v = 0x1F
            for row, names in KEYROWS.items():
                rowbit = (~row) & 255
                if not (hi & rowbit):
                    for i, n in enumerate(names):
                        if n in self.keys: v &= ~(1 << i)
            return v | 0xE0
        if lo == 0x1F:
            return self.kempston
        if port == 0x253B:
            return self.nr[self.nrsel]
        return 0xFF

    def nextreg(self, r, v):
        self.nr[r] = v
        if 0x50 <= r <= 0x57:
            self.mmu[r - 0x50] = None if (v == 0xFF and r < 0x52) else v
        elif r == 0x40:
            self.palphase = 0
        elif r in (0x41, 0x44):
            sel = (self.nr[0x43] >> 4) & 7
            name = {0: 'ula', 4: 'ula', 1: 'l2', 5: 'l2', 2: 'spr', 6: 'spr'}.get(sel)
            idx = self.nr[0x40]
            if r == 0x41:
                self.pal[name][idx] = (v << 1) | (1 if v & 3 else 0)
                self.nr[0x40] = (idx + 1) & 255
            else:
                if self.palphase == 0:
                    self.pal[name][idx] = (v << 1); self.palphase = 1
                else:
                    self.pal[name][idx] = (self.pal[name][idx] & 0x1FE) | (v & 1); self.palphase = 0
                    self.nr[0x40] = (idx + 1) & 255

    def port_out(self, port, v):
        lo = port & 255
        if port == 0x243B: self.nrsel = v
        elif port == 0x253B: self.nextreg(self.nrsel, v)
        elif port == 0x303B:
            self.sprsel = v & 127; self.sprbyte = 0; self.pataddr = (v & 63) * 256
        elif port == 0x123B: self.l2ctrl = v
        elif lo == 0x57:
            s = self.sattr[self.sprsel]; s[self.sprbyte] = v; self.sprbyte += 1
            if self.sprbyte == 4 and not (s[3] & 0x40):
                s[4] = 0; self.sprbyte = 5
            if self.sprbyte == 5:
                self.sprbyte = 0; self.sprsel = (self.sprsel + 1) & 127
        elif lo == 0x5B:
            self.patterns[self.pataddr & 0x3FFF] = v; self.pataddr += 1
        elif lo == 0xFE:
            self.border = v & 7

    # ---------------- CPU ----------------
    def step(self):
        self.icount += 1
        op = self.fetch()
        x, y, z = op >> 6, (op >> 3) & 7, op & 7
        if op == 0x76:
            self.halted = True; return
        if x == 1:
            self.setr(y, self.getr(z)); return
        if x == 2:
            self.alu(y, self.getr(z)); return
        if op == 0xCB:
            return self.cb()
        if op == 0xED:
            return self.ed()
        if op in (0xDD, 0xFD):
            raise RuntimeError(f"IX/IY not supported pc={self.pc-1:04x}")
        if x == 0:
            if z == 0:
                if y == 0: return
                if y == 1: raise RuntimeError("ex af,af' unsupported")
                if y == 2:
                    d = self.fetch(); d = d - 256 if d > 127 else d
                    self.b = (self.b - 1) & 255
                    if self.b: self.pc = (self.pc + d) & 0xFFFF
                    return
                d = self.fetch(); d = d - 256 if d > 127 else d
                if y == 3 or self.cond(y - 4): self.pc = (self.pc + d) & 0xFFFF
                return
            if z == 1:
                p, q = y >> 1, y & 1
                if q == 0: self.setrr(p, self.fetch16())
                else:
                    r = self.hl + self.getrr(p)
                    self.f = (self.f & (SF | ZF | PF)) | (CF if r > 0xFFFF else 0)
                    self.hl = r & 0xFFFF
                return
            if z == 2:
                if y == 0: self.wr(self.bc, self.a)
                elif y == 1: self.a = self.rd(self.bc)
                elif y == 2: self.wr(self.de, self.a)
                elif y == 3: self.a = self.rd(self.de)
                elif y == 4: self.wr16(self.fetch16(), self.hl)
                elif y == 5: self.hl = self.rd16(self.fetch16())
                elif y == 6: self.wr(self.fetch16(), self.a)
                else: self.a = self.rd(self.fetch16())
                return
            if z == 3:
                p, q = y >> 1, y & 1
                self.setrr(p, self.getrr(p) + (-1 if q else 1)); return
            if z in (4, 5):
                v = self.getr(y); r = (v + (1 if z == 4 else -1)) & 255
                f = (self.f & CF) | (r & 0x80) | (ZF if r == 0 else 0)
                if z == 4: f |= (PF if v == 0x7F else 0) | (HF if (v & 15) == 15 else 0)
                else: f |= NF | (PF if v == 0x80 else 0) | (HF if (v & 15) == 0 else 0)
                self.f = f; self.setr(y, r); return
            if z == 6:
                self.setr(y, self.fetch()); return
            if z == 7:
                a = self.a; c = self.f & CF
                keep = self.f & (SF | ZF | PF)
                if y == 0: c = a >> 7; a = ((a << 1) | c) & 255
                elif y == 1: c = a & 1; a = (a >> 1) | (c << 7)
                elif y == 2: nc = a >> 7; a = ((a << 1) | c) & 255; c = nc
                elif y == 3: nc = a & 1; a = (a >> 1) | (c << 7); c = nc
                elif y == 5: self.a = a ^ 255; self.f |= HF | NF; return
                elif y == 6: self.f = (self.f & (SF | ZF | PF)) | CF; return
                elif y == 7: self.f = (self.f & (SF | ZF | PF)) | ((self.f & CF) ^ 1); return
                else: raise RuntimeError("daa unsupported")
                self.a = a; self.f = keep | c; return
        if x == 3:
            if z == 0:
                if self.cond(y): self.pc = self.pop()
                return
            if z == 1:
                p, q = y >> 1, y & 1
                if q == 0:
                    v = self.pop()
                    if p == 3: self.a, self.f = v >> 8, v & 255
                    else: self.setrr(p, v)
                    return
                if p == 0: self.pc = self.pop(); return
                if p == 1: raise RuntimeError("exx unsupported")
                if p == 2: self.pc = self.hl; return
                self.sp = self.hl; return
            if z == 2:
                t = self.fetch16()
                if self.cond(y): self.pc = t
                return
            if z == 3:
                if y == 0: self.pc = self.fetch16(); return
                if y == 2: self.port_out(self.a << 8 | self.fetch(), self.a); return
                if y == 3: self.a = self.port_in(self.a << 8 | self.fetch()); return
                if y == 5:
                    self.d, self.e, self.h, self.l = self.h, self.l, self.d, self.e; return
                if y == 6: self.iff = 0; return
                if y == 7: self.iff = 1; return
                raise RuntimeError(f"unsupported {op:02x}")
            if z == 4:
                t = self.fetch16()
                if self.cond(y): self.push(self.pc); self.pc = t
                return
            if z == 5:
                p, q = y >> 1, y & 1
                if q == 0:
                    self.push((self.a << 8 | self.f) if p == 3 else self.getrr(p)); return
                if p == 0:
                    t = self.fetch16(); self.push(self.pc); self.pc = t; return
                raise RuntimeError(f"unsupported {op:02x}")
            if z == 6:
                self.alu(y, self.fetch()); return
            raise RuntimeError(f"rst unsupported {op:02x} at {self.pc-1:04x}")
        raise RuntimeError(f"unhandled {op:02x}")

    def cb(self):
        op = self.fetch(); x, y, z = op >> 6, (op >> 3) & 7, op & 7
        v = self.getr(z)
        if x == 0:
            c = self.f & CF
            if y == 0: nc = v >> 7; r = ((v << 1) | nc) & 255
            elif y == 1: nc = v & 1; r = (v >> 1) | (nc << 7)
            elif y == 2: nc = v >> 7; r = ((v << 1) | c) & 255
            elif y == 3: nc = v & 1; r = (v >> 1) | (c << 7)
            elif y == 4: nc = v >> 7; r = (v << 1) & 255
            elif y == 5: nc = v & 1; r = (v >> 1) | (v & 0x80)
            elif y == 7: nc = v & 1; r = v >> 1
            else: raise RuntimeError("sll")
            self.f = (r & 0x80) | (ZF if r == 0 else 0) | PARITY[r] | nc
            self.setr(z, r)
        elif x == 1:
            self.f = (self.f & CF) | HF | (0 if v & (1 << y) else ZF | PF) | (SF if y == 7 and v & 0x80 else 0)
        elif x == 2: self.setr(z, v & ~(1 << y))
        else: self.setr(z, v | (1 << y))

    def ed(self):
        op = self.fetch(); x, y, z = op >> 6, (op >> 3) & 7, op & 7
        if x == 1:
            if z == 0:
                v = self.port_in(self.bc)
                if y != 6: self.setr(y, v)
                self.f = (self.f & CF) | (v & 0x80) | (ZF if v == 0 else 0) | PARITY[v]; return
            if z == 1: self.port_out(self.bc, self.getr(y) if y != 6 else 0); return
            if z == 2:
                p, q = y >> 1, y & 1
                c = self.f & CF; hl = self.hl; v = self.getrr(p)
                if q == 0:
                    r = hl - v - c
                    f = NF | (CF if r < 0 else 0)
                    f |= PF if ((hl ^ v) & (hl ^ r) & 0x8000) else 0
                else:
                    r = hl + v + c
                    f = CF if r > 0xFFFF else 0
                    f |= PF if ((hl ^ ~v) & (hl ^ r) & 0x8000) else 0
                r &= 0xFFFF
                f |= (SF if r & 0x8000 else 0) | (ZF if r == 0 else 0)
                self.f = f; self.hl = r; return
            if z == 3:
                p, q = y >> 1, y & 1; nn = self.fetch16()
                if q == 0: self.wr16(nn, self.getrr(p))
                else: self.setrr(p, self.rd16(nn))
                return
            if z == 4:
                v = self.a; self.a = 0; self.alu(2, v); return
            if z == 5:
                self.pc = self.pop(); self.iff = 1 if y == 1 else self.iff; return
            if z == 6:
                self.im = [0, 0, 1, 2, 0, 0, 1, 2][y]; return
            if z == 7 and y == 0:
                self.i = self.a; return
        if op == 0xB0:   # ldir
            while True:
                self.wr(self.de, self.rd(self.hl)); self.hl = self.hl + 1; self.de = self.de + 1
                self.bc = self.bc - 1; self.icount += 1
                if self.bc == 0: break
            self.f &= ~(PF | HF | NF); return
        if op == 0xB8:   # lddr
            while True:
                self.wr(self.de, self.rd(self.hl)); self.hl = self.hl - 1; self.de = self.de - 1
                self.bc = self.bc - 1; self.icount += 1
                if self.bc == 0: break
            self.f &= ~(PF | HF | NF); return
        if op == 0xB3:   # otir
            while True:
                v = self.rd(self.hl); self.b = (self.b - 1) & 255
                self.port_out(self.bc, v); self.hl = self.hl + 1; self.icount += 1
                if self.b == 0: break
            self.f |= ZF; return
        raise RuntimeError(f"unsupported ED {op:02x} at {self.pc-2:04x}")

    # ---------------- frame driver ----------------
    def run_frame(self, maxinstr=200000):
        """Runs until HALT, then services an interrupt. Returns instructions used."""
        start = self.icount
        while not self.halted:
            self.step()
            if self.icount - start > maxinstr:
                raise RuntimeError(f"no HALT within {maxinstr} instructions, pc={self.pc:04x}")
        used = self.icount - start
        self.halted = False
        self.frame += 1
        if self.iff and self.im == 2:
            self.iff = 0
            self.push(self.pc)
            self.pc = self.rd16(self.i << 8 | 0xFF)
        return used

    def render(self):
        img = np.zeros((192, 256, 3), np.uint8)
        trans = self.nr[0x14]
        if self.l2ctrl & 2:
            bank = self.nr[0x12]
            raw = b''.join(self.pages[2 * bank + k] for k in range(6))
            idx = np.frombuffer(raw, np.uint8).reshape(192, 256)
            lut = np.array([rgb9_to_rgb(v) for v in self.pal['l2']], np.uint8)
            img = lut[idx]
        # sprites
        if self.nr[0x15] & 1:
            for s in self.sattr:
                if not s[3] & 0x80: continue
                x = s[0] | (s[2] & 1) << 8; y = s[1] | ((s[4] & 1) << 8 if s[3] & 0x40 else 0)
                pat = np.frombuffer(bytes(self.patterns[(s[3] & 63) * 256:(s[3] & 63) * 256 + 256]), np.uint8).reshape(16, 16)
                if s[2] & 2: pat = np.rot90(pat, -1)
                if s[2] & 8: pat = pat[:, ::-1]
                if s[2] & 4: pat = pat[::-1, :]
                sx = 1 << ((s[4] >> 3) & 3) if s[3] & 0x40 else 1
                sy = 1 << ((s[4] >> 1) & 3) if s[3] & 0x40 else 1
                pat = np.repeat(np.repeat(pat, sy, 0), sx, 1)
                for j in range(pat.shape[0]):
                    for i in range(pat.shape[1]):
                        p = pat[j, i]
                        if p == self.nr[0x4B]: continue
                        px, py = x - 32 + i, y - 32 + j
                        if 0 <= px < 256 and 0 <= py < 192:
                            img[py, px] = rgb9_to_rgb(self.pal['spr'][(p + (s[2] & 0xF0)) & 255])
        # ULA on top (priority USL)
        scr = self.pages[10]
        for row in range(192):
            base = ((row & 0xC0) << 5) | ((row & 7) << 8) | ((row & 0x38) << 2)
            for col in range(32):
                bits = scr[base + col]
                attr = scr[0x1800 + (row >> 3) * 32 + col]
                br = 8 if attr & 0x40 else 0
                for k in range(8):
                    idx = (attr & 7) + br if bits & (0x80 >> k) else 16 + br + ((attr >> 3) & 7)
                    v9 = self.pal['ula'][idx]
                    if (v9 >> 1) == trans: continue
                    img[row, col * 8 + k] = rgb9_to_rgb(v9)
        bc = [(0, 0, 0), (0, 0, 200), (200, 0, 0), (200, 0, 200), (0, 200, 0), (0, 200, 200), (200, 200, 0), (200, 200, 200)][self.border]
        out = np.zeros((192 + 32, 256 + 32, 3), np.uint8); out[:] = bc
        out[16:208, 16:272] = img
        return Image.fromarray(out)
