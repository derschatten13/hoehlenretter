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
time.sleep(6); keys("space"); time.sleep(0.2); keys(); time.sleep(0.2)
log.append(("state", mem('state')))
until(lambda: mem('hx') >= 168, ['p'], 10); keys(); log.append(("hx", mem('hx'), "hy", mem('hy', 1)))
ok = until(lambda: mem('spalive') == 0, ['space'], 12); log.append(("spider dead", ok)); time.sleep(0.15); shot("z_spider")
keys()
until(lambda: mem('hx') >= 207, ['p'], 5); keys()
until(lambda: mem('hy', 1) > 140 and mem('grounded'), [], 5); log.append(("bottom", mem('hx'), mem('hy', 1)))
prev = 999
t0 = time.time()
while time.time() - t0 < 6:
    keys('o'); time.sleep(0.15)
    hx = mem('hx')
    if hx == prev: break
    prev = hx
keys(); log.append(("at wall", mem('hx'), mem('state')))
keys('a'); time.sleep(0.1); keys('p'); time.sleep(0.9); keys()
time.sleep(0.45); shot("z_boom"); time.sleep(1.0)
log.append(("wallok", mem('wallok'), "state", mem('state')))
t0 = time.time()
while time.time() - t0 < 10:
    hx, hy, st = mem('hx'), mem('hy', 1), mem('state')
    if st != 1: break
    keys(*(['o', 'q'] if 92 < hx < 145 and hy > 128 else ['o']))
keys(); time.sleep(0.3)
log.append(("final state", mem('state'), mem('hx'), mem('hy', 1)))
time.sleep(3); shot("z_win")
print(log)
