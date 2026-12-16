import sys
from callers import code
def refs(k,target,span=0):
    a0,ws=code(k); out=[]
    for i,w in enumerate(ws):
        if (w>>26)==15 and ((w>>16)&31)==0:
            rd=(w>>21)&31; hi=w&0xffff
            for j in range(i+1,min(i+6,len(ws))):
                v=ws[j]; op=v>>26
                if ((v>>16)&31)==rd and op in (14,24,32,34,36,38,40,44,46,48,50,52,54,56):
                    lo=v&0xffff
                    if lo>=0x8000: lo-=0x10000
                    t=(hi<<16)+lo
                    if target<=t<=target+span: out.append((a0+i*4,t))
    return out
if __name__=='__main__':
    k=sys.argv[1]; t=int(sys.argv[2],16); sp=int(sys.argv[3],16) if len(sys.argv)>3 else 0
    r=refs(k,t,sp); print(k,len(r)); print([(hex(a),hex(x)) for a,x in r][:40])
