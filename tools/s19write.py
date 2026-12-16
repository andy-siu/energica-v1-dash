"""Writes (address, bytes) segments as an S3 .s19 in the same shape as the VT3 images:
S0 header, 32-byte S3 records, S7 start address."""
import struct

def rec(kind, addr, data, alen=4):
    body = bytes([len(data) + alen + 1]) + addr.to_bytes(alen, 'big') + data
    return 'S%d%s%02X\n' % (kind, body.hex().upper(), (~sum(body)) & 0xFF)

def write(path, segs, entry, header=b'', width=32):
    with open(path, 'w', newline='\r\n') as f:
        f.write(rec(0, 0, header, 2))
        for a, d in segs:
            for i in range(0, len(d), width):
                f.write(rec(3, a + i, d[i:i + width]))
        f.write(rec(7, entry, b''))

def read_entry(path):
    for line in open(path):
        if line.startswith('S7'):
            return int(line[4:12], 16)

if __name__ == '__main__':
    import sys, os, hashlib
    sys.path.insert(0, os.path.dirname(__file__))
    from s19img import imgs, PATHS, load
    out = '/tmp/roundtrip.s19'
    write(out, imgs['new'], read_entry(PATHS['new']))
    assert load(out) == imgs['new'], 'segments differ'
    a = open(PATHS['new']).read(); b = open(out).read()
    print('segments equal; byte-identical file:', a == b, len(a), len(b))
