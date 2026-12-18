import socket, time, json, os
L = json.load(open("labels.json"))
class Z:
    def __init__(s):
        s.s = socket.create_connection(("127.0.0.1", 10000)); s.s.settimeout(5)
        s.read()
    def read(s):
        out = b""
        while not out.endswith(b"command> "):
            out += s.s.recv(65536)
        return out[:-9].decode(errors="replace").strip()
    def cmd(s, c):
        s.s.sendall((c + "\n").encode()); return s.read()
z = Z()
ROWS = ['FE', 'FD', 'FB', 'F7', 'EF', 'DF', 'BF', '7F']
KEY = {'q': (2, 0), 'a': (1, 0), 'o': (5, 1), 'p': (5, 0), 'space': (7, 0)}
def keys(*ks):
    rows = [0x1F] * 8
    for k in ks:
        r, b = KEY[k]; rows[r] &= ~(1 << b)
    z.cmd("set-ui-io-ports " + "".join("%02x" % v for v in rows) + "00")
def mem(name, off=0):
    line = z.cmd("hexdump %d 1" % (L[name] + off))
    return int(line.split()[1], 16)
def shot(n):
    z.cmd("save-screen " + os.path.abspath(n + ".bmp"))

log = []
def until(cond, ks, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        keys(*ks(*()) if callable(ks) else ks)
        if cond(): return True
        time.sleep(0.01)
    return False

keys('space'); time.sleep(0.3); keys()
time.sleep(0.5); shot("zd_light1"); time.sleep(0.13); shot("zd_light2")
until(lambda: mem('hy', 1) <= 22, ['q'], 5)
until(lambda: mem('hx') >= 58, ['p'] , 3)
keys('p','q'); time.sleep(0.05)
t0=time.time()
while time.time()-t0<3 and not mem('lampoff'):
    hy=mem('hy',1)
    keys(*(['space','q'] if hy>24 else ['space']))
keys(); print("lampoff", mem('lampoff'))
time.sleep(0.05); shot("zd_spark")
until(lambda: mem('hx') >= 140, ['p'], 4); keys(); time.sleep(0.8); shot("zd_dark1")
until(lambda: mem('hx') >= 175, ['p'], 4); keys(); time.sleep(0.4)
ok = until(lambda: mem('spalive') == 0, ['space'], 12); print("spider", ok)
time.sleep(0.05); shot("zd_dark2")
