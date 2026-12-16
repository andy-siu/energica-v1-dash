"""Fingerprint old-image functions in the new image with immediates masked."""
from callers import code
def mask(w):
    op=w>>26
    if op==18: return w&0xfc000003
    if op==16: return w&0xffff0003
    if op in (7,8,10,11,12,13,14,15,20,21,24,25,26,27,28,29,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47): return w&0xffff0000
    return w
oa,ow=code('old'); na,nw=code('new')
nm=[mask(w) for w in nw]
def body(addr,maxn=600):
    i=(addr-oa)//4; out=[]
    while i<len(ow) and len(out)<maxn:
        out.append(ow[i]); i+=1
        if out[-1]==0x4e800020: break
    return out
def find(addr,minlen=0):
    b=[mask(w) for w in body(addr)]
    hits=[na+i*4 for i in range(len(nm)-len(b)) if nm[i:i+len(b)]==b]
    return len(b),hits
if __name__=='__main__':
    import sys
    for a in sys.argv[1:]:
        n,h=find(int(a,16)); print(a,n,[hex(x) for x in h])
