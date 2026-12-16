"""Map old r13 offsets to new ones by pairing instructions of fingerprint-matched functions."""
import struct,collections,sys
from fp import oa,ow,na,nw,mask
nmb=b''.join(struct.pack('>I',mask(w)) for w in nw)
def s16(x): return x-65536 if x&0x8000 else x
# function boundaries in old: start at stwu r1 prologue, end at first blr
starts=[i for i,w in enumerate(ow) if (w>>16)==0x9421 and (ow[i+1]==0x7c0802a6)]
votes=collections.defaultdict(collections.Counter)
matched=0;tried=0
for i in starts:
    j=i
    while j<len(ow) and ow[j]!=0x4e800020 and j-i<800: j+=1
    body=ow[i:j+1]
    if len(body)<12: continue
    tried+=1
    raw=b''.join(struct.pack('>I',mask(w)) for w in body)
    p=nmb.find(raw); 
    while p>=0 and p%4: p=nmb.find(raw,p+1)
    if p<0: continue
    if nmb.find(raw,p+4)>=0: continue   # ambiguous
    matched+=1
    k=p//4
    for a,b in zip(body,nw[k:k+len(body)]):
        if (a>>16&31)==13 and (a>>26) in range(32,48) and (b>>16&31)==13 and a>>26==b>>26:
            votes[s16(a&0xffff)][s16(b&0xffff)]+=1
        if (a>>26)==14 and (a>>16&31)==13 and (b>>26)==14 and (b>>16&31)==13:
            votes[s16(a&0xffff)][s16(b&0xffff)]+=1
print('functions',tried,'matched uniquely',matched,file=sys.stderr)
mp={}
for o,c in votes.items():
    (n,cnt),=c.most_common(1); mp[o]=(n,cnt,sum(c.values()))
if __name__=='__main__':
    import pickle; pickle.dump(mp,open('/tmp/map13.pkl','wb'))
    d=collections.Counter(n-o for o,(n,c,t) in mp.items()); print(d.most_common(8))
