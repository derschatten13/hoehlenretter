import json, sys
from emu import Next
L = json.load(open("labels.json"))
m = Next(); m.load_nex("HOEHLENRETTER.nex")
def v(name, off=0): return m.rd(L[name] + off)
shots = {}
maxi = 0
log = []
def frame(keys=(), shot=None):
    global maxi
    m.keys = set(keys)
    n = m.run_frame(); maxi = max(maxi, n)
    if shot: m.render().resize((288*3, 224*3), 0).save(shot)
# boot + title
for i in range(3): frame()
frame(shot="t_title.png")
frame(['space']); frame(['space']); frame(); frame()
print("state after start:", v('state'))
phase = 1; wait = 0; t = 0
STATES = {0:'title',1:'play',2:'dead',3:'win'}
while t < 2500:
    t += 1
    st = v('state'); hx = v('hx'); hy = v('hy', 1); spy = v('spy'); spalive = v('spalive')
    keys = []
    if st == 2:
        log.append((t, 'DEAD', phase, hx, hy)); frame(); 
        # wait for respawn
        while v('state') == 2: frame()
        phase = 1; continue
    if st == 3:
        log.append((t, 'WIN', hx, hy)); frame(shot="t_win.png"); break
    if phase == 1:          # walk to x=170 on platform
        if hx < 168: keys = ['p']
        else: phase = 2
    if phase == 2:          # shoot spider
        keys = ['space']
        if not spalive: phase = 3; t3 = t
        if t % 60 == 0: pass
    if phase == 3:          # into the shaft
        keys = ['p'] if hx < 207 else []
        if hy > 140 and v('grounded'): phase = 4
    if phase == 4:          # walk left to the wall
        keys = ['o']
        if hx <= 170 and v('grounded'):
            prev = hx
            frame(['o']); frame(['o'])
            if v('hx') == prev:
                phase = 5
    if phase == 5:
        keys = ['a']; phase = 6; t6 = t
    elif phase == 6:          # escape right
        keys = ['p'] if t - t6 < 40 else []
        if t - t6 > 95:
            phase = 7
            if not v('wallok'): log.append((t, 'wall destroyed'))
    if phase == 7:          # go left, fly over lava
        keys = ['o']
        if 92 < hx < 145 and hy > 128: keys.append('q')
    if t in (40, 200) or (phase == 6 and t - t6 in (60, 92)) or (phase==2 and t%25==0):
        frame(keys, shot=f"t_{t}.png"); continue
    frame(keys)
print("phase", phase, "t", t, "state", STATES[v('state')], "hx", v('hx'), "hy", v('hy',1))
print("log", log)
print("max instructions per frame:", maxi)
