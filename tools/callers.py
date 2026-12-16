import struct,sys
from s19img import imgs
def code(k):
    a0,d=[(a,d) for a,d in imgs[k] if a==0x21000][0]; n=len(d)//4
    return a0,struct.unpack('>%dI'%n,d[:n*4])
def callers(k,target):
    a0,ws=code(k); out=[]
    for i,w in enumerate(ws):
        if (w>>26)==18 and (w&3)==1:   # bl
            off=w&0x03fffffc
            if off&0x2000000: off-=0x4000000
            if a0+i*4+off==target: out.append(a0+i*4)
    return out
def li_before(k,addr,reg=3,back=6):
    a0,ws=code(k); i=(addr-a0)//4
    for j in range(i-1,i-back,-1):
        w=ws[j]
        if (w>>26)==14 and ((w>>21)&31)==reg and ((w>>16)&31)==0: return w&0xffff
        if (w>>26)==18: break
    return None
if __name__=='__main__':
    k=sys.argv[1]; t=int(sys.argv[2],16)
    cs=callers(k,t); print(k,len(cs),'callers')
    for c in cs:
        v=li_before(k,c)
        print(hex(c),v)
