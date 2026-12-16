"""Classify r13-relative globals used by the 2019 chrono block."""
from callers import code
import collections
a0,ws=code('old')
LO,HI=0x62adc,0x64b30+0x400
def s16(x): return x-65536 if x&0x8000 else x
use=collections.defaultdict(lambda:[0,0,set()])  # off -> [inside,outside,opkinds]
for i,w in enumerate(ws):
    op=w>>26; ra=(w>>16)&31; ad=a0+i*4
    if ra!=13: continue
    if op in (14,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47):
        o=s16(w&0xffff)
        if o>=-0x8000:
            u=use[o]; u[0 if LO<=ad<HI else 1]+=1
            u[2].add({14:'addr',32:'lwz',34:'lbz',36:'stw',38:'stb',40:'lhz',44:'sth',42:'lha'}.get(op,str(op)))
if __name__=='__main__':
    priv=[(o,u) for o,u in use.items() if u[0] and not u[1]]
    shared=[(o,u) for o,u in use.items() if u[0] and u[1]]
    print('private',len(priv),'shared',len(shared))
    print('PRIVATE:',' '.join('%s(%d)'%(hex(o),u[0]) for o,u in sorted(priv)))
    print('SHARED:',' '.join('%s(%d/%d)'%(hex(o),u[0],u[1]) for o,u in sorted(shared)))
