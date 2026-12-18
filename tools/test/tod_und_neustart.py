import json
from emu import Next
L = json.load(open("labels.json"))
m = Next(); m.load_nex("HOEHLENRETTER.nex")
v = lambda n,o=0: m.rd(L[n]+o)
def fr(k=()):
    m.keys=set(k); m.run_frame()
for i in range(4): fr()
fr(['space']); fr(); fr()
# 1) Spinne berührt
m.wr(L['hx'],205); m.wr(L['hy']+1,v('spy'))
fr(); print("Spinne -> state", v('state'), "(2=tot)")
for i in range(80): fr()
print("nach Respawn: state", v('state'), "hx", v('hx'))
# 2) Mauer sprengen, dann in Lava fallen
m.wr(L['hx'],175); m.wr(L['hy']+1,150); m.wr(L['spalive'],0)
for i in range(10): fr(['o'])
fr(['a'])
for i in range(40): fr(['p'])
for i in range(60): fr()
print("Mauer ok?", v('wallok'), "Kachel:", m.rd(0xE000+30*64+38))
m.wr(L['hx'],104); m.wr(L['hy']+1,150)
for i in range(30): fr()
print("Lava -> state", v('state'))
for i in range(80): fr()
print("nach Respawn: Mauer ok?", v('wallok'), "Kachel:", m.rd(0xE000+30*64+38), "state", v('state'))
m.render().resize((288*2,224*2),0).save("t_reset.png")
# 3) Gewinnen und Neustart
m.wr(L['hx'],40); m.wr(L['hy']+1,150)
fr(); print("Bergmann -> state", v('state'))
fr(['space']); fr(); print("Neustart -> state", v('state'), "hx", v('hx'))
