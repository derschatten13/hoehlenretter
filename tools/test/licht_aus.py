import json
from emu import Next
L = json.load(open("labels.json"))
m = Next(); m.load_nex("HOEHLENRETTER.nex")
v = lambda n,o=0: m.rd(L[n]+o)
mx = 0
def fr(k=()):
    global mx
    m.keys=set(k); mx = max(mx, m.run_frame())
for i in range(4): fr()
fr(['space']); fr(); fr()
for i in range(30): fr()
m.render().resize((288*2,224*2),0).save("d_light.png")
print("curpal", v('curpal'))
# Held fliegt zur Laterne hoch und schießt nach rechts
m.wr(L['hx'],60); m.wr(L['hy']+1,26); m.wr(L['face'],0)
fr(['space','q']); fr(['space','q'])
print("lampoff", v('lampoff'), "curpal", v('curpal'))
for i in range(40): fr(['p'] if i<25 else [])
m.render().resize((288*2,224*2),0).save("d_dark1.png")
for i in range(70): fr(['p'])
m.render().resize((288*2,224*2),0).save("d_dark2.png")
# in den Schacht hinunter
m.wr(L['spalive'],0)
for i in range(60): fr(['p'])
for i in range(40): fr(['o'])
m.render().resize((288*2,224*2),0).save("d_dark3.png")
# sterben -> Licht wieder an?
m.wr(L['hx'],104); m.wr(L['hy']+1,150)
for i in range(120): fr()
print("nach Tod: lampoff", v('lampoff'), "state", v('state'), "ULA leer:", sum(m.pages[10][:6144])==0)
m.render().resize((288*2,224*2),0).save("d_after.png")
print("max Befehle/Frame", mx)
