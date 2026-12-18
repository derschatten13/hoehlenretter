"""Minimal two-pass Z80 assembler (subset) producing a memory image for a ZX Spectrum Next .nex file."""
import re, sys

R8 = {'b': 0, 'c': 1, 'd': 2, 'e': 3, 'h': 4, 'l': 5, '(hl)': 6, 'a': 7}
R16 = {'bc': 0, 'de': 1, 'hl': 2, 'sp': 3}
R16P = {'bc': 0, 'de': 1, 'hl': 2, 'af': 3}
CC = {'nz': 0, 'z': 1, 'nc': 2, 'c': 3, 'po': 4, 'pe': 5, 'p': 6, 'm': 7}
ALU = {'add': 0, 'adc': 1, 'sub': 2, 'sbc': 3, 'and': 4, 'xor': 5, 'or': 6, 'cp': 7}
SIMPLE = {'nop': [0x00], 'halt': [0x76], 'di': [0xF3], 'ei': [0xFB], 'ret': [0xC9], 'rlca': [0x07], 'rrca': [0x0F],
          'rla': [0x17], 'rra': [0x1F], 'cpl': [0x2F], 'scf': [0x37], 'ccf': [0x3F], 'exx': [0xD9],
          'ldir': [0xED, 0xB0], 'lddr': [0xED, 0xB8], 'otir': [0xED, 0xB3], 'neg': [0xED, 0x44],
          'reti': [0xED, 0x4D]}
ROT = {'rlc': 0, 'rrc': 1, 'rl': 2, 'rr': 3, 'sla': 4, 'sra': 5, 'srl': 7}


class AsmError(Exception):
    pass


class Assembler:
    def __init__(self):
        self.labels = {}
        self.mem = {}          # address -> byte (64K logical, slot-mapped by 'bank' directive)
        self.banks = {}        # bank -> bytearray(16384)
        self.bins = {}

    def split_args(self, s):
        out, depth, cur, q = [], 0, '', None
        for ch in s:
            if q:
                cur += ch
                if ch == q: q = None
                continue
            if ch in '"\'':
                q = ch; cur += ch; continue
            if ch == '(': depth += 1
            if ch == ')': depth -= 1
            if ch == ',' and depth == 0:
                out.append(cur.strip()); cur = ''
            else:
                cur += ch
        if cur.strip(): out.append(cur.strip())
        return out

    def ev(self, expr):
        e = expr.strip()
        e = re.sub(r'\$([0-9a-fA-F]+)', r'0x\1', e)
        e = re.sub(r'%([01]+)', r'0b\1', e)
        e = re.sub(r'(?<![\w.])\.(\w+)', lambda m: self.scope + '__' + m.group(1), e)
        e = e.replace('$', '__PC__')
        ns = dict(self.labels); ns['__PC__'] = self.pc
        try:
            v = eval(e, {'__builtins__': {}}, ns)
        except NameError as ex:
            if self.passno == 1:
                return 0
            raise AsmError(f"unknown symbol in '{expr}': {ex}")
        return int(v)

    def is_mem(self, op):
        return op.startswith('(') and op.endswith(')')

    def emit(self, bs):
        for b in bs:
            if self.passno == 2:
                if not (0 <= b <= 255):
                    raise AsmError(f"byte out of range {b}")
                bank = self.slotbank[self.pc >> 14]
                self.banks.setdefault(bank, bytearray(16384))[self.pc & 0x3FFF] = b
            self.pc += 1

    def w(self, v):
        v &= 0xFFFF
        return [v & 255, v >> 8]

    def n8(self, v):
        if not -128 <= v <= 255: raise AsmError(f"8-bit value out of range: {v}")
        return v & 255

    def encode(self, mn, ops):
        o = [x.lower() if x.lower() in R8 or x.lower() in R16 or x.lower() in ('af', 'i', '(c)', '(de)', '(bc)', '(sp)', "af'") or x.lower() in CC else x for x in ops]
        if mn in SIMPLE and not ops:
            return SIMPLE[mn]
        if mn == 'im':
            return [0xED, {0: 0x46, 1: 0x56, 2: 0x5E}[self.ev(ops[0])]]
        if mn == 'ld':
            a, b = o
            if a in R8 and b in R8:
                if a == '(hl)' and b == '(hl)': raise AsmError('ld (hl),(hl)')
                return [0x40 | R8[a] << 3 | R8[b]]
            if a == 'i' and b == 'a': return [0xED, 0x47]
            if a == 'sp' and b == 'hl': return [0xF9]
            if a == 'a' and b == '(bc)': return [0x0A]
            if a == 'a' and b == '(de)': return [0x1A]
            if a == '(bc)' and b == 'a': return [0x02]
            if a == '(de)' and b == 'a': return [0x12]
            if a in R8 and self.is_mem(b) and b not in R8:
                if a != 'a': raise AsmError('ld r,(nn) only for a')
                return [0x3A] + self.w(self.ev(b[1:-1]))
            if self.is_mem(a) and a not in R8 and b in R8:
                if b != 'a': raise AsmError('ld (nn),r only for a')
                return [0x32] + self.w(self.ev(a[1:-1]))
            if a in R8:
                return [0x06 | R8[a] << 3, self.n8(self.ev(b))]
            if a in R16 and self.is_mem(b):
                v = self.ev(b[1:-1])
                if a == 'hl': return [0x2A] + self.w(v)
                return [0xED, 0x4B | R16[a] << 4] + self.w(v)
            if self.is_mem(a) and b in R16:
                v = self.ev(a[1:-1])
                if b == 'hl': return [0x22] + self.w(v)
                return [0xED, 0x43 | R16[b] << 4] + self.w(v)
            if a in R16:
                return [0x01 | R16[a] << 4] + self.w(self.ev(b))
            raise AsmError('bad ld')
        if mn in ('push', 'pop'):
            return [(0xC5 if mn == 'push' else 0xC1) | R16P[o[0]] << 4]
        if mn in ALU:
            if mn in ('add', 'adc', 'sbc') and len(o) == 2 and o[0] == 'hl':
                r = R16[o[1]]
                return {'add': [0x09 | r << 4], 'adc': [0xED, 0x4A | r << 4], 'sbc': [0xED, 0x42 | r << 4]}[mn]
            src = o[-1]
            if len(o) == 2 and o[0] != 'a': raise AsmError('alu dest must be a')
            if src in R8: return [0x80 | ALU[mn] << 3 | R8[src]]
            return [0xC6 | ALU[mn] << 3, self.n8(self.ev(src))]
        if mn in ('inc', 'dec'):
            r = o[0]
            if r in R8: return [(0x04 if mn == 'inc' else 0x05) | R8[r] << 3]
            if r in R16: return [(0x03 if mn == 'inc' else 0x0B) | R16[r] << 4]
            raise AsmError('bad inc/dec')
        if mn == 'jp':
            if len(o) == 1:
                if o[0] == '(hl)': return [0xE9]
                return [0xC3] + self.w(self.ev(o[0]))
            return [0xC2 | CC[o[0]] << 3] + self.w(self.ev(o[1]))
        if mn == 'call':
            if len(o) == 1: return [0xCD] + self.w(self.ev(o[0]))
            return [0xC4 | CC[o[0]] << 3] + self.w(self.ev(o[1]))
        if mn == 'ret' and len(o) == 1:
            return [0xC0 | CC[o[0]] << 3]
        if mn in ('jr', 'djnz'):
            tgt = self.ev(o[-1])
            d = tgt - (self.pc + 2)
            if self.passno == 2 and not -128 <= d <= 127: raise AsmError(f'jr out of range {d}')
            d &= 255
            if mn == 'djnz': return [0x10, d]
            if len(o) == 1: return [0x18, d]
            if CC[o[0]] > 3: raise AsmError('bad jr cc')
            return [0x20 | CC[o[0]] << 3, d]
        if mn == 'out':
            if o[0] == '(c)': return [0xED, 0x41 | R8[o[1]] << 3]
            return [0xD3, self.n8(self.ev(o[0][1:-1]))]
        if mn == 'in':
            if o[1] == '(c)': return [0xED, 0x40 | R8[o[0]] << 3]
            return [0xDB, self.n8(self.ev(o[1][1:-1]))]
        if mn == 'ex':
            if o == ['de', 'hl']: return [0xEB]
            if o[0] == 'af': return [0x08]
        if mn in ROT:
            return [0xCB, ROT[mn] << 3 | R8[o[0]]]
        if mn in ('bit', 'res', 'set'):
            b = self.ev(o[0]); base = {'bit': 0x40, 'res': 0x80, 'set': 0xC0}[mn]
            return [0xCB, base | b << 3 | R8[o[1]]]
        raise AsmError(f'unknown instruction {mn} {ops}')

    def run_pass(self, lines):
        self.pc = 0
        self.scope = ''
        self.slotbank = {0: None, 1: 5, 2: 2, 3: 0}
        for lineno, raw in enumerate(lines, 1):
            line = raw.split(';')[0].rstrip() if '"' not in raw else self.strip_comment(raw)
            if not line.strip(): continue
            try:
                self.do_line(line)
            except AsmError as e:
                raise AsmError(f"line {lineno}: {raw.strip()} -> {e}")

    def strip_comment(self, raw):
        q = False; out = ''
        for ch in raw:
            if ch == '"': q = not q
            if ch == ';' and not q: break
            out += ch
        return out.rstrip()

    def define(self, name, val):
        if self.passno == 1 and name in self.labels and self.labels[name] != val and not name.startswith('_'):
            raise AsmError(f'duplicate label {name}')
        self.labels[name] = val

    def do_line(self, line):
        m = re.match(r'^(\.?[A-Za-z_]\w*):(.*)$', line.strip()) if not line[0].isspace() else None
        if m:
            name = m.group(1)
            if name.startswith('.'):
                name = self.scope + '__' + name[1:]
            else:
                self.scope = name
            self.define(name, self.pc)
            line = ' ' + m.group(2)
            if not line.strip(): return
        m = re.match(r'^([A-Za-z_]\w*)\s+equ\s+(.*)$', line.strip(), re.I)
        if m:
            self.define(m.group(1), self.ev(m.group(2))); return
        parts = line.strip().split(None, 1)
        mn = parts[0].lower()
        args = self.split_args(parts[1]) if len(parts) > 1 else []
        if mn == 'org':
            self.pc = self.ev(args[0]); return
        if mn == 'slot':   # slot <16k slot 0-3>, <bank>
            self.slotbank[self.ev(args[0])] = self.ev(args[1]); return
        if mn == 'db':
            for a in args:
                if a.startswith('"'):
                    self.emit([ord(c) for c in a[1:-1]])
                else:
                    self.emit([self.n8(self.ev(a))])
            return
        if mn == 'dw':
            for a in args: self.emit(self.w(self.ev(a)))
            return
        if mn == 'ds':
            n = self.ev(args[0]); v = self.ev(args[1]) if len(args) > 1 else 0
            self.emit([v] * n); return
        if mn == 'incbin':
            self.emit(list(self.bins[args[0].strip('"')])); return
        self.emit(self.encode(mn, args))

    def assemble(self, src, bins):
        self.bins = bins
        lines = src.splitlines()
        self.passno = 1; self.run_pass(lines)
        self.passno = 2; self.run_pass(lines)
        return self.banks


def write_nex(path, banks, sp, pc, entry_bank=0):
    hdr = bytearray(512)
    hdr[0:4] = b'Next'; hdr[4:8] = b'V1.2'
    hdr[8] = 0
    hdr[9] = len(banks)
    hdr[10] = 0; hdr[11] = 0
    hdr[12:14] = bytes([sp & 255, sp >> 8]); hdr[14:16] = bytes([pc & 255, pc >> 8])
    for b in banks: hdr[18 + b] = 1
    hdr[134] = 0
    hdr[139] = entry_bank
    order = [5, 2, 0, 1, 3, 4] + list(range(6, 112))
    with open(path, 'wb') as f:
        f.write(hdr)
        for b in order:
            if b in banks:
                assert len(banks[b]) == 16384
                f.write(banks[b])
