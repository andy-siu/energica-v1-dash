"""Stages the stock 2019 dashboard image (with the chronometer) for dash-flash.

    python image2019.py OUT.s19

Assumes, without proof, that the 2019 image runs on a 2023 bike (docs/test-2019-image.md).
The file is copied byte for byte after every S-record checksum, address and the entry point
have been checked; nothing is rewritten. Prints the segment sizes and a SHA-256.
"""
import hashlib, shutil, sys
import s19img

def check(path):
    n = {'0': 2, '1': 2, '2': 3, '3': 4, '7': 4, '8': 3, '9': 2}
    entry = None
    with open(path) as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line: continue
            if line[0] != 'S' or line[1] not in n: raise SystemExit('%s:%d: not an S-record' % (path, ln))
            b = bytes.fromhex(line[2:])
            if b[0] != len(b) - 1: raise SystemExit('%s:%d: bad length' % (path, ln))
            if (sum(b[:-1]) + b[-1]) & 0xFF != 0xFF: raise SystemExit('%s:%d: bad checksum' % (path, ln))
            if line[1] == '7': entry = int.from_bytes(b[1:5], 'big')
    return entry

def main():
    out = sys.argv[1]
    src = s19img.PATHS['old']
    entry = check(src)
    segs = s19img.load(src)
    internal = [(a, len(d)) for a, d in segs if a < 0x70000000]
    external = [(a, len(d)) for a, d in segs if a >= 0x70000000]
    shutil.copyfile(src, out)
    print('source  ', src)
    print('entry   ', hex(entry) if entry is not None else 'none')
    print('internal', [(hex(a), n) for a, n in internal], sum(n for _, n in internal), 'bytes')
    print('external', [(hex(a), n) for a, n in external], sum(n for _, n in external), 'bytes')
    print('sha256  ', hashlib.sha256(open(out, 'rb').read()).hexdigest())
    print('wrote   ', out)

if __name__ == '__main__': main()
