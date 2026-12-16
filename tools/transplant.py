"""Dry run of the chrono transplant: copy old[LO:HI) and classify every word that needs a rewrite."""
import json, collections, os
from callers import code
oa, ow = code('old')
def _starts():
    return [oa + i * 4 for i in range(len(ow) - 1) if (ow[i] >> 16) == 0x9421 and ow[i + 1] == 0x7c0802a6]
_S = _starts()
def extent(f):
    nxt = [x for x in _S if x > f]
    return f, nxt[0]
# chrono-only functions (no 2023 counterpart): lap list, display/aggregate, 0x121 conversion, their inits
FUNCS = [0x63290, 0x632f4, 0x6454c, 0x64ad0, 0x64b34]
RANGES = [extent(f) for f in FUNCS]
LO, HI = RANGES[0][0], RANGES[-1][1]
HELPERS = {0x2e49c: 0x2e49c, 0x20830: 0x20830, 0x9d410: 0x9d78c, 0x9d0f8: 0x9d474,
           0x9cef0: 0x9d26c, 0x9cf54: 0x9d2d0, 0x9d768: 0x9dabc, 0x9d80c: 0x9db60,
           0x81040: 0x813c0, 0x81210: 0x81590, 0x81ed0: 0x82250, 0x602f4: 0x5ecb0, 0x608e8: 0x5f2a4}
R13 = {int(k, 16): int(v, 16) for k, v in json.load(open(os.path.join(os.path.dirname(__file__), '../docs/r13-map.json')))['mapped'].items()}
def s16(x): return x - 65536 if x & 0x8000 else x
def run():
    cls = collections.defaultdict(list)
    addrs = [a for lo, hi in RANGES for a in range(lo, hi, 4)]
    for a in addrs:
        w = ow[(a - oa) // 4]; op = w >> 26
        if op == 18:
            off = w & 0x03fffffc
            if off & 0x2000000: off -= 0x4000000
            t = a + off
            if any(lo <= t < hi for lo, hi in RANGES): cls['branch_internal'].append(a)
            elif t in HELPERS: cls['call_helper'].append((a, t))
            else: cls['call_other'].append((a, t))
        elif op == 16:
            cls['bc'].append(a)
        elif op in range(32, 48) or op == 14:
            if (w >> 16 & 31) == 13:
                o = s16(w & 0xffff)
                cls['r13_mapped' if o in R13 else 'r13_unmapped'].append((a, o))
        if op == 15 and (w & 0xffff) in (0x6001, 0x6000, 0x4000, 0x11, 0x10, 0x12, 0x13, 0x14, 0x70):
            cls['lis_%x' % (w & 0xffff)].append(a)
    return cls
if __name__ == '__main__':
    c = run()
    print('ranges', [(hex(a), hex(b)) for a, b in RANGES], sum(b - a for a, b in RANGES), 'bytes')
    for k, v in sorted(c.items()): print(k, len(v))
    print('call_other targets:', sorted({hex(t) for a, t in c['call_other']}))
    print('r13 unmapped offsets:', sorted({hex(o) for a, o in c['r13_unmapped']}))
