"""Builds a patched 2023 dashboard image with the 2019 chronometer logic transplanted.

    python build.py OUT.s19 [--report FILE] [--force]

Reads the stock images through s19img (ENERGICA_FIRMWARE). Copies the chrono-only
functions from the 2019 image into a new flash segment, rewrites every reference
through the maps in docs/, and hooks them in with two trampolines. Every rewrite is
logged. If any reference cannot be mapped the output is NOT written (unless --force,
which is for inspection only, never for flashing).

Status: the logic transplant and hooks are done; the Settings menu entry, widget
tree and chrono-private state allocation are NOT, so a patched image is not usable
yet. See docs/patch-format.md and docs/findings.md.
"""
import argparse, collections, json, os, struct, sys
import transplant as T
from s19img import imgs
import s19write

NEW_BASE = 0xf7800                 # after the stock data segment (ends 0xf778c)
SETUP_FIRST, SETUP_COUNT = 0x7da24, 197     # 2023 setup list: consecutive bl
FRAME_HOOK = 0x552e8               # 2023 frame loop: the bl 0x6f5e8 (old 0x743b8 slot)
FRAME_ORIG = 0x6f5e8
# functions in the old image that are copied (chrono-only, plus helpers with no 2023 twin)
CHRONO = [0x63290, 0x632f4, 0x6454c, 0x64ad0, 0x64b34]
SUPPORT = [0x9cd50, 0x71580]
OTHER = {0x741f8: 0x702a0, 0x743b8: 0x6f5e8}   # shared, use the 2023 versions
NOP = 0x60000000
SETUP_INITS = [0x63290, 0x64ad0]   # called once at startup
FRAME_CALLS = [0x6454c, 0x64b34]   # per frame, 0x121 conversion then the glue

def s16(x): return x - 65536 if x & 0x8000 else x
def rel(w, a):
    off = w & 0x03fffffc
    return a + (off - 0x4000000 if off & 0x2000000 else off)
def mkb(w, a, target):
    d = target - a
    if not -0x2000000 <= d < 0x2000000 or d & 3: raise ValueError('branch out of range %x->%x' % (a, target))
    return (w & ~0x03fffffc & 0xffffffff) | (d & 0x03fffffc)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--report'); ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    nw_segs = [(a, bytes(d)) for a, d in imgs['new']]
    new_end = max(a + len(d) for a, d in nw_segs if a < 0x100000)
    assert new_end <= NEW_BASE, 'stock image grew past the new segment base'

    # layout: every copied function, in order, 4-byte aligned
    fn = {}                      # old start -> (old end, new start)
    cur = NEW_BASE
    for f in CHRONO + SUPPORT:
        lo, hi = T.extent(f)
        fn[f] = (hi, cur); cur += hi - lo
    tramp_setup = cur; cur += 4 * (8 + len(SETUP_INITS))
    tramp_frame = cur; cur += 4 * (8 + len(FRAME_CALLS))
    end = cur

    log, errors = [], collections.defaultdict(list)
    out = bytearray()
    placed = {}
    def newaddr(old):
        for f, (hi, base) in fn.items():
            if f <= old < hi: return base + (old - f)
    for f in CHRONO + SUPPORT:
        hi, base = fn[f]
        for a in range(f, hi, 4):
            w = T.ow[(a - T.oa) // 4]; op = w >> 26; na_ = base + (a - f); nw = w
            if op == 18:
                t = rel(w, a); lk = w & 1
                if (w & 2) == 0 and newaddr(t) is not None:
                    nw = mkb(w, na_, newaddr(t)); why = 'internal'
                elif t in T.HELPERS: nw = mkb(w, na_, T.HELPERS[t]); why = 'helper %x->%x' % (t, T.HELPERS[t])
                elif t in OTHER: nw = mkb(w, na_, OTHER[t]); why = 'shared %x->%x' % (t, OTHER[t])
                elif t == 0x9ccd4: nw = NOP; why = 'error report dropped'
                else: errors['unmapped call'].append('%x -> %x' % (a, t)); why = None
                if nw != w and why: log.append('%x: %08x -> %08x (%s)' % (na_, w, nw, why))
            elif op in range(32, 48) or op == 14:
                if (w >> 16 & 31) == 13:
                    o = s16(w & 0xffff)
                    if o in T.R13:
                        nw = (w & 0xffff0000) | (T.R13[o] & 0xffff); log.append('%x: r13 %x -> %x' % (na_, o, T.R13[o]))
                    else: errors['r13 offset has no 2023 slot'].append('%x: %x' % (a, o))
            elif op == 15 and (w & 0xffff) == 0x6001:
                errors['chrono RAM (lis 0x6001) not relocated'].append('%x' % a)
            elif op == 15 and (w & 0xffff) in (0x11, 0x10, 0x12, 0x13, 0x14, 0x70):
                errors['flash table/widget reference not ported'].append('%x: lis %x' % (a, w & 0xffff))
            out += struct.pack('>I', nw)
    assert cur - len(out) >= NEW_BASE

    def tramp(first_call, calls, hook, orig):
        w = [0x9421fff0, 0x7c0802a6, 0x90010014]
        base = tramp_setup if first_call else tramp_frame
        seq = ([orig] if orig else []) + calls
        for t in seq:
            w.append(mkb(0x48000001, base + 4 * len(w), t))
        w += [0x80010014, 0x7c0803a6, 0x38210010, 0x4e800020]
        return w
    # setup hook: the last bl of the list; keep its call, then run the chrono inits
    last = SETUP_FIRST + 4 * (SETUP_COUNT - 1)
    def stock_word(addr):
        for a, d in nw_segs:
            if a <= addr < a + len(d): return struct.unpack('>I', d[addr - a:addr - a + 4])[0]
    for a in range(SETUP_FIRST, last + 4, 4):
        if stock_word(a) >> 26 != 18 or stock_word(a) & 3 != 1: errors['setup list'].append('%x is not a bl' % a)
    setup_orig = rel(stock_word(last), last)
    fr = stock_word(FRAME_HOOK)
    if rel(fr, FRAME_HOOK) != FRAME_ORIG or fr & 3 != 1: errors['frame hook'].append('%x is not bl %x' % (FRAME_HOOK, FRAME_ORIG))
    ts = tramp(True, [fn[f][1] for f in SETUP_INITS], last, setup_orig)
    tf = tramp(False, [fn[f][1] for f in FRAME_CALLS], FRAME_HOOK, FRAME_ORIG)
    code = bytes(out) + struct.pack('>%dI' % len(ts), *ts) + struct.pack('>%dI' % len(tf), *tf)
    patched = {last: mkb(stock_word(last), last, tramp_setup), FRAME_HOOK: mkb(fr, FRAME_HOOK, tramp_frame)}
    for a, w in patched.items(): log.append('%x: hook %08x -> %08x' % (a, stock_word(a), w))

    lines = ['new segment %x..%x (%d bytes)' % (NEW_BASE, NEW_BASE + len(code), len(code)),
             'setup trampoline %x, frame trampoline %x' % (tramp_setup, tramp_frame), ''] + log
    lines.append('')
    for k, v in errors.items():
        lines.append('UNRESOLVED %s: %d' % (k, len(v))); lines += ['   ' + x for x in v[:40]]
    if args.report: open(args.report, 'w').write('\n'.join(lines) + '\n')
    print(lines[0]); print(lines[1]); print('rewrites logged:', len(log))
    for k, v in errors.items(): print('UNRESOLVED %s: %d' % (k, len(v)))
    bad = sum(len(v) for v in errors.values())
    if bad and not args.force:
        print('\n%d unresolved reference(s): not writing %s' % (bad, args.out)); return 1
    segs = []
    for a, d in nw_segs:
        d = bytearray(d)
        for p, w in patched.items():
            if a <= p < a + len(d): d[p - a:p - a + 4] = struct.pack('>I', w)
        segs.append((a, bytes(d)))
    segs.insert(len([s for s in segs if s[0] < 0x100000]), (NEW_BASE, code))
    s19write.write(args.out, segs, 0x20A14)
    print('wrote', args.out); return 0

if __name__ == '__main__': sys.exit(main())
