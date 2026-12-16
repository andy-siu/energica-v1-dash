"""Absolute RAM references (lis + addi/ld/st) per image."""
from callers import code
import collections
def s16(x): return x-65536 if x&0x8000 else x
def refs(k):
    a0,ws=code(k); out=collections.defaultdict(list)
    for i,w in enumerate(ws):
        if (w>>26)==15 and ((w>>16)&31)==0:     # lis rD
            hi=w&0xffff
            if hi not in (0x4000,0x6000,0x6001,0x6002): continue
            rd=(w>>21)&31
            for j in range(i+1,min(i+6,len(ws))):
                v=ws[j]; op=v>>26
                if ((v>>16)&31)==rd and op in (14,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47):
                    out[(hi<<16)+s16(v&0xffff)].append(a0+j*4)
                    break
    return out
if __name__=='__main__':
    import sys
    LO,HI=0x62adc,0x64b30+0x400
    r=refs('old'); ins=collections.Counter(); 
    pr=[];sh=[]
    for a,l in sorted(r.items()):
        i=sum(LO<=x<HI for x in l); o=len(l)-i
        if i: (pr if not o else sh).append((a,i,o))
    print('private abs',len(pr),'shared abs',len(sh))
    print('PRIV',' '.join('%x(%d)'%(a,i) for a,i,o in pr))
    print('SHARED',' '.join('%x(%d/%d)'%x for x in sh))
