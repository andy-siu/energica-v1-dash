import sys
from s19img import imgs
k=sys.argv[1]; a=int(sys.argv[2],16); n=int(sys.argv[3],16)
for s,d in imgs[k]:
    if s<=a<s+len(d):
        for o in range(0,n,16):
            print(f'{a+o:08x}',d[a-s+o:a-s+o+16].hex(' ',4))
        break
