import sys
from callers import *
def fstart(k,addr):
    a0,ws=code(k); i=(addr-a0)//4
    while i>0:
        w=ws[i]
        if (w>>16)>=0x9421 and (w>>16)<=0x9421 and (w&0x8000): return a0+i*4
        i-=1
def show(k,fn):
    cs=callers(k,fn)
    print(k,hex(fn),len(cs),'callers')
    return cs
if __name__=='__main__':
    k=sys.argv[1]; addr=int(sys.argv[2],16)
    fs=fstart(k,addr); print('function start',hex(fs))
    cs=show(k,fs)
    print([ (hex(c),li_before(k,c)) for c in cs][:60])
