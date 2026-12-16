"""Extract the CAN RX tables {handler, id, flags, 0xff000000} from both dash images."""
import struct
from s19img import imgs
def table(k):
    out = {}
    for s, d in imgs[k]:
        for i in range(0, len(d) - 16, 4):
            h, cid, fl, tail = struct.unpack('>4I', d[i:i + 16])
            if tail == 0xff000000 and 0x21000 <= h < 0xa0000 and 0 < cid < 0x800 and (fl & 0xff) in (1, 2, 3):
                out.setdefault(cid, []).append((s + i, h, fl))
    return out
if __name__ == '__main__':
    o, n = table('old'), table('new')
    print('old ids', len(o), 'new ids', len(n))
    print('only old:', sorted(hex(x) for x in set(o) - set(n)))
    print('only new:', sorted(hex(x) for x in set(n) - set(o)))
    print('flags differ:', [(hex(c), hex(o[c][0][2]), hex(n[c][0][2])) for c in sorted(set(o) & set(n)) if o[c][0][2] != n[c][0][2]])
