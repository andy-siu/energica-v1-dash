import sys
from capstone import *
from s19img import imgs
def dis(k,addr,n):
    md=Cs(CS_ARCH_PPC,CS_MODE_32|CS_MODE_BIG_ENDIAN)
    for a,d in imgs[k]:
        if a<=addr<a+len(d):
            o=addr-a
            for i in md.disasm(d[o:o+n*4],addr): print(f'{i.address:08x}  {i.mnemonic} {i.op_str}')
            return
if __name__=='__main__':
    for spec in sys.argv[1:]:
        k,a,n=spec.split(':')
        print('---',spec); dis(k,int(a,16),int(n))
