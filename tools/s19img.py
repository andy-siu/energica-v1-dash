"""Loads the two VT3 V1 dashboard images as lists of (address, bytes) segments.

'old' is the 2019 build (has the chronometer), 'new' the 2023 build (does not).
The firmware tree location can be overridden with the ENERGICA_FIRMWARE environment variable.
"""
import os

FIRMWARE = os.environ.get(
    'ENERGICA_FIRMWARE', '/Users/andy.siu/git/energica/energica-bms-tools/firmware')
PATHS = {
    'old': FIRMWARE + '/ZNNR1A1B5MS000079-EN-034/2019-04-26_09_41_15_uc1P3Nuv_vt3_app.s19',
    'new': FIRMWARE + '/ZNNR1A1B5MS000079-EN/2023-08-01_06_49_06_fOaTYyxV_vt3_app.s19',
}


def load(path):
    segs = []
    cur = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line.startswith('S') or line[1] not in '123':
                continue
            n = {'1': 2, '2': 3, '3': 4}[line[1]]
            cnt = int(line[2:4], 16)
            addr = int(line[4:4 + 2 * n], 16)
            data = bytes.fromhex(line[4 + 2 * n:2 + 2 * cnt])
            if cur and cur[0] + len(cur[1]) == addr:
                cur[1].extend(data)
            else:
                cur = [addr, bytearray(data)]
                segs.append(cur)
    return [(a, bytes(d)) for a, d in segs]


imgs = {k: load(p) for k, p in PATHS.items()}
