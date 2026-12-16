import struct
from s19img import imgs
def get(k,a,n):
    for s,d in imgs[k]:
        if s<=a<s+len(d): return d[a-s:a-s+n]
cfg={'old':(0xb2f68,522),'new':(0xa3764,555)}
def strings(k):
    base,n=cfg[k]; out={}
    for i in range(n):
        p=struct.unpack('>I',get(k,base+4*i,4))[0]
        r=get(k,p+4,48)
        out[i]=r.split(b'\0')[0].decode('latin1')
    return out
def desc(k):
    # words (id<<16) followed by word whose value is a pointer (0x104ec0-like), in data segment
    res={}
    for s,d in imgs[k]:
        if s<0xa0000 or s>0x100000: continue
        for o in range(0,len(d)-8,4):
            w=struct.unpack('>I',d[o:o+4])[0]
            if w&0xffff==0 and 0<(w>>16)<cfg[k][1]:
                nxt=struct.unpack('>I',d[o+4:o+8])[0]
                if nxt in NEXT[k]: res.setdefault(w>>16,[]).append(s+o)
    return res
NEXT={'old':{0x104ec0},'new':set()}
