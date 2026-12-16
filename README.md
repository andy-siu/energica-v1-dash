# energica-v1-dash

Reverse-engineering and patch work for the VT3 V1 dashboard firmware (PowerPC e500, big-endian).
Goal: bring the lap-timer ("chronometer") back into the 2023 dashboard image, which dropped it.
Flashing is done with the `dash-flash` command in the emcool firmware (`emcool` repo, branch `dash-flash`).

Firmware images are not stored here. They are read from `energica-bms-tools/firmware`
(override with `ENERGICA_FIRMWARE`):

- `old` = `ZNNR1A1B5MS000079-EN-034/2019-04-26_..._vt3_app.s19` (has the chronometer)
- `new` = `ZNNR1A1B5MS000079-EN/2023-08-01_..._vt3_app.s19` (does not)

## Make targets

`make setup` (venv with capstone), `make check`, `make roundtrip`, `make disasm A=new:2e49c:20`, `make image2019` (stages the 2019 image with the chronometer, see `docs/test-2019-image.md`), `make clean`.
`make build` runs `tools/build.py`, which refuses to write an image while references are unresolved (it is at present). Pass `VENV=/path` to reuse a venv.

## Layout

- `docs/findings.md` - what is known about both images (addresses, structures, conclusions).
- `tools/` - small analysis scripts. They need `pip install capstone`. Run them from `tools/` without `-I`
  (they import `s19img`). Examples: `python d.py old:2e49c:20` (disassemble), `python callers.py old 2e49c`
  (callers of a function), `python hx.py new a26d0 40` (hex dump), `python ids.py` helpers.
- `tools/ghidra/` - headless Ghidra scripts. Import with language `PowerPC:BE:32:e500` (the default
  PowerPC language loops in function-body repair and writes gigabytes of log), base 0x20000, a flat
  binary built from the S-record segments below 0x100000. Ghidra needs the script directory on
  `-scriptPath` and no same-named file in the current directory.
- `patches/` - patch descriptions and generated patch files, once there are any.

## Rules

- Never flash an unreviewed patch to a dashboard that cannot be replaced.
- Keep notes in `docs/findings.md` as facts are verified; mark guesses as guesses.
