# Patch format (decision)

## Decision

The port is a **Python build script** (`tools/build.py`, not written yet) that
reads the stock 2023 `.s19`, applies a fixed list of edits and writes a new
`.s19`. No patch file format of our own, and no modified image is committed
(images stay out of git; see `.gitignore`).

Why a script rather than a binary diff or IPS-style patch: nearly every edit is
derived, not typed. Relocating 7 KB of 2019 code means rewriting bl targets,
r13 displacements and lis/addi pairs from the maps in `docs/`, and a script can
regenerate that and list every rewritten instruction for review.

## Shape of the output

1. **Same file layout.** CRLF, S0 header, S3 records, S7 entry 0x20A14.
   `tools/s19write.py` writes this and round-trips the stock 2023 image to the
   same segments (the record split differs from the original at segment
   ends, which the flasher does not care about: it works on contiguous data).
2. **New code and data go in a new segment after the stock image.** The stock
   code segment (0x21000..0xa01bc) is full and runs straight into the data
   segment (0xa0200..0xf778c). The 2019 image used flash up to 0x1135bc, so
   about 0xf7800..0x113000 (~110 KB) should be free in 2023. It must be
   confirmed the part has flash there (the 2019 build proves it did at that
   address).
3. **Existing bytes are changed only at hook points**, each a single `b`/`bl`
   to the new segment (and the saved instruction replayed there) or a table
   edit:
   - module registration: add the chrono init call to the setup list;
   - frame loop: add the chrono page/state functions to the per-frame calls;
   - the Settings menu: insert the Chronometer item into its child array
     (the array is moved into the new segment and grown by one entry);
   - string ids: no change needed, the strings 383.. already exist in 2023.
4. **Transplanted code is copied from the 2019 image and rewritten**:
   - `bl` to a library helper -> new address from the table in `findings.md`;
   - `0x9cd50` -> a hand-written copy placed in the new segment;
   - r13 displacement -> `docs/r13-map.json` for shared state, newly allocated
     slots for chrono-private state;
   - absolute RAM: `0x6000b6f0` stays, lap array and text buffers go to a new
     region, 0x60010400.. (unverified free RAM).
   Every rewrite is logged to `work/rewrites.txt`, and the script fails if an
   instruction in the copied range uses an address that is in neither map.

## Checksums and the flasher

The `dash-flash` tool computes the per-packet CRCs itself from the s19, so the
patched file needs no CRC of its own. What is **unknown** is whether the
dashboard checks an application-level checksum at boot (the 2019 image has an
extra 0x1bc-byte segment at 0x113400 that the 2023 image lacks, so it is not
required for 2023 to boot). Before any flash:

- run `dash-flash --probe` on a dashboard that can be replaced;
- flash the **unpatched** 2023 image through the same path first and confirm
  it boots;
- only then flash the patched image, again to a replaceable unit.

## Verification we can do without a dashboard

- re-disassemble the output and confirm every `bl` in the transplanted block
  lands on a known function start;
- confirm no instruction in the block references an unmapped r13 slot;
- diff stock vs patched: only hook points and the new segment may differ;
- check memory overlaps (new code, new data, RAM) in the script.

Behaviour (does a lap record, does the menu draw) cannot be checked without
hardware; there is no PowerPC e500 emulator in this setup.

## Open items before writing build.py

- a tiny PowerPC encoder (b, bl, lis, ori, addi, lwz, stw, cmplw, bc, blr);
- locate the 2023 setup list (counterpart of 0x7d750), frame-loop call site and
  Settings child array;
- confirm free flash and free RAM;
- identify what the two 0x121 words are.
