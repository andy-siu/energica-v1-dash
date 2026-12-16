# Findings: chronometer in the 2019 vs 2023 V1 dashboard images

Both images: PowerPC e500 (big-endian, `isel` is used). Code is the segment at 0x21000; the segment at
0xaff00 (2019) / 0xa0200 (2023) is data (string tables, widget descriptors).

## Strings

- Two language tables (English, Italian) of 32-bit pointers to records `[u16 len][u16 len][text]`.
- `getString(id, lang)` is at 0x2e49c in both images (2019: id < 0x209; 2023: id < 0x22b). Ids shifted
  by about +15 in 2023. Chronometer is id 368 (2019) / 383 (2023); Preferences 367 / 382.
- The chronometer strings (Chronometer, Chrono activation, Chrono ON/OFF, Last 50 laps) still exist in
  the 2023 string table, so the strings alone prove nothing.

## GUI

- The UI is a generated widget tree. A widget descriptor holds `id << 16` followed by a pointer, plus
  coordinates, RAM object addresses (0x4000xxxx) and code pointers to tiny generated callbacks that read
  bytes through r13 (small data) or write a text pointer.
- 2019 has descriptors for the Chronometer menu item (Settings menu items sit at y 0x54, 0x6f, 0x8d:
  Preferences, Chronometer, Service), the CHRONOMETER page, Chrono activation, Chrono ON/OFF, LAP,
  Time:, Max Speed:, Last 50 laps, Clear all, and Confirm?/YES/NO. 2023 has none of them.

## Logic

- 2019 chrono module: setup function 0x63290, body 0x632f4 (3380 bytes; 50-lap ring using `li r4,50`
  and the modulo helper at 0x9cd50, between 0x63354 and 0x63d78). Lap records near 0x6000b6f0; text
  buffers from 0x6000ff98 with stride 0x106. Page glue callbacks 0x51c5c..0x52f00; widget descriptors
  0xf3f18..0xf6b00. Modules are set up from a list of `bl` calls starting at 0x7d770.
- 2023 has no `li r4,50` cluster, no 0x106 stride and no such setup list: the logic is gone, not
  only the GUI.

## Porting needs (not started)

Re-link every call into shared code and every r13 / 0x6001xxxx global (all moved), register the module,
add the Settings menu entry, copy the widget tree with remapped string ids, and find what triggers a lap
and where speed comes from in the 2023 build. No emulator: a dashboard is the only test.

## Step 1: what feeds the 2019 chronometer (partial, inconclusive)

- `0x632f4` only reads and formats: it calls the shared mod/format helpers and
  reads bytes at +0x1d9/+0x1da of a record. It never stores to them.
- `0x6000b6f0` (`lis 0x6001; addi -0x4910`) is a shared state block used by
  about 60 functions, so it is not a lap table. Do not use it to find writers.
- The only functions storing to offsets +0x1d9..+0x1e0 are `0x6ca64`, `0x6cc5c`
  and `0x77f64`. `0x6ca64` and `0x6cc5c` are module init routines (called from
  the setup list at `0x7d8a0`/`0x7d8a4`, working on the r13-0x7ab8 block), so
  these offsets belong to a different structure, not laps.
- Not found yet: the lap start/stop trigger, the speed source, and the code that
  writes lap times. Next idea: trace stores to the r13-0x77a7 byte (lap index)
  and look at the 0x9d410 helper's callers.

## Step 1 update: the lap trigger is the mode button (user-confirmed)

- The chronometer is a set of generated state-chart functions at about
  0x62adc..0x64b30 in the 2019 image (e.g. 0x62adc, 0x62f84, 0x632f4, 0x6408c,
  0x6436c, 0x64950, 0x64a14). Each has a first-run flag byte, an init routine
  that copies tables with 0x20830, and a body run once per frame.
- 0x62f84 is the chrono page state machine. It reads the page state bytes
  r13-0x76ec (screen) and r13-0x76f0 (sub-screen) plus button event flag bytes
  at r13-0x763d and r13-0x7638. A press moves the lap-history cursor
  (r13-0x77a7, wraps 0..0x2b) and changes page. 0x632f4 draws the list.
- -0x76ec/-0x76f0 are shared by all pages, so they are the GUI's page state,
  not chrono-private.
- Consequence: no speed or CAN input is needed to start/stop laps. The inputs
  are the button flags and the page state, which the 2023 image also has under
  other addresses. Still to find: the code that timestamps laps (a timer tick
  source) and the button flag producers.

## Step 2: shared helpers, old -> new (tools/fp.py, immediates masked)

| old | new | notes |
|---|---|---|
| 0x2e49c getString | 0x2e49c | unchanged address |
| 0x9d410 | 0x9d78c | +0x37c |
| 0x9d0f8 | 0x9d474 | +0x37c |
| 0x9cef0 | 0x9d26c | +0x37c |
| 0x9cf54 | 0x9d2d0 | +0x37c |
| 0x9d768 | 0x9dabc | +0x354 (second candidate 0x9db10) |
| 0x9d80c | 0x9db60 | +0x354 |
| 0x9cd50 | not matched | the 2019 form is a bounds-checked callback dispatch; the 2023 code around 0x9d0a8 is restructured |
| 0x20830 | not matched | memcpy-style routine; identify by behaviour |

Five of the seven chrono helpers match exactly in structure, so they are
unchanged library code that moved. 0x9cd50 (called 43 times by the lap list)
and 0x20830 still need a manual match.

### Step 2 resolved

- 0x20830 (memmove-style copy) is at the same address, 0x20830, in the new
  image with identical code. (The fingerprint missed it only because the old
  function continues into a second loop.)
- 0x9cd50 is a checked-index helper: returns r3 if r3 < r4 (unsigned), else
  reports error (-0xb) through 0x9ccd4 and returns 0. The 2019 image has the
  only `li r4,-0xb` in the code; the 2023 image has none, so the checks were
  compiled out and 0x9cd50 has no 2023 counterpart. The port must supply its
  own copy of this helper, or replace the 93 call sites' behaviour (the lap list
  uses it 43 times).

## Step 3 (globals): r13 small-data map  (tools/globals.py, tools/map13.py)

Method: every function with a unique masked-fingerprint match in the 2023 image
(264 of 932) has its r13-relative offsets paired instruction by instruction;
a mapping is accepted only if every vote agrees (no conflicts occurred).
Result is in docs/r13-map.json.

- 11 offsets are private to the chrono block (-0x7b26/-0x7b25, -0x7890,
  -0x7850, -0x784c, -0x7848, -0x7840, -0x7838, -0x7834, -0x7830, -0x7828):
  the per-module run flags and state. The port allocates new slots for these.
- 39 shared offsets map cleanly, including the GUI page state
  (-0x76ec -> -0x774c, -0x76ee -> -0x774e, -0x76f0 -> -0x7750), the button
  flags (-0x763d -> -0x7679, -0x7638 -> -0x7674) and the chrono page cursor
  bytes (-0x7764..-0x7766 -> -0x77c4..-0x77c6).
- 44 shared offsets are unmapped. They include the lap cursor -0x77a7/-0x77a8,
  the lap fields -0x7700..-0x7706 and -0x77b8, i.e. data the chrono owns that
  the 2023 image dropped, so they need new slots as well. Some (-0x76f2..-0x76f7,
  -0x76eb) are probably GUI state and need a manual match.
- Still to do: the 0x6001xxxx and 0x4000xxxx absolute RAM references, and
  finding free r13 and RAM space in the 2023 image.

## Step 3 (absolute RAM) (tools/absrefs.py)

- The chrono block has only four absolute RAM references in the 2019 image:
  0x6000b6f0 (shared state struct, 41 refs in chrono), 0x6000ff98 (per-lap text
  buffers, base of 50 * 0x106), 0x600105bc and 0x6000ff8c.
- 0x6000b6f0 keeps its address in 2023 (128 matching votes), but its layout
  changed. In 2019 the lap records are at struct +0x1d9..+0x368 (50 x 8 bytes)
  and +0x368..+0x37a; in 2023 those offsets are used by other fields
  (+0x1dc, +0x1e0, +0x1e2.. exist). The lap records therefore cannot live in the
  struct at their old offsets. The port needs its own lap array.
- 0x6000ff98, 0x600105bc and 0x6000ff8c have no 2023 counterpart: they are
  chrono-only data that the 2023 build dropped.
- RAM: the stack top is 0x40010000 in both images (SRAM 0x4000xxxx); the 2019
  image used absolute statics up to 0x600130b8, the 2023 image only up to
  0x60010228. So roughly 0x60010400..0x60013400 (about 12 KB) is probably free
  in 2023, enough for the ~13 KB the 2019 chrono used, but this is NOT verified:
  I have not found the linker's end-of-RAM / bss clear bounds.

## Step 3 (inputs): CAN 0x121 feeds the chrono block

- 0x6454c (old) converts two int16 signals with 2019-only float code
  (constant 0x3ff9bfdf7e8038a0 = 1.609344, km/mile) and writes results to the
  chrono's r13 slots (-0x77f0, -0x77f2, -0x77f4, -0x77f6). Signals: -0x74f8
  (x10, unit-converted) and -0x74fa (divided by 12, offsets 0x7d0).
- Both signals are written only by the CAN RX handler 0x54a20 (old), whose RX
  table entry is {handler, id 0x121, timeout 1000 ms (0x3e8), ...} at 0x103dc4.
  The matching power-off handler 0x55684 zeroes them when the frame times out.
- The 2023 image still has the 0x121 entry (table 0xeda6c, handler 0x52238) with
  the same decoding: byte0 bit0 -> flag, bytes 2-3 -> int16, bytes 4-5 -> int16.
  Slot map for the 0x121 signals (old -> new): flag byte -0x74f6 -> -0x74f4,
  word1 -0x74f8 -> -0x74f6, word2 -0x74fa -> -0x74f8, and the cleared
  "no data" byte -0x73f4 -> -0x73d3.
- So the speed/time inputs exist in 2023 and the port reads them from the new
  slots; no new CAN plumbing is needed.
- Not yet decoded: what the two 0x121 words really are (speed is likely
  word1 x10; word2 is converted in 12-unit steps). Checking against a CAN log
  of 0x121 on a bike would settle it.

## Step 4: hook points

2019 (old):
- Setup list: 197 consecutive `bl` starting at 0x7d6a8. The chrono block is 11
  inits at 0x7d770..0x7d798 -> 0x62a78, 0x62f20, 0x63290, 0x64028, 0x64308,
  0x644e8, 0x64828, 0x648ec, 0x649b0, 0x64a80, 0x64ad0.
- Frame loop: a run of 14 `bl` at 0x56fa4; 0x6454c (the 0x121 conversion) is
  called at 0x56fd4 between 0x69d9c and 0x743b8. 0x62adc is called from
  0x58cb0 and 0x6408c from 0x58cd0 (both inside 0x57e44); 0x64b34 from 0x56d30
  and 0x6488c from 0x56cb8 (in 0x56c28/0x56c98 area).
- Navigation: 0x62f84 (chrono page) is called from the big GUI navigation state
  machines 0x58da0 (from 0x5a3d8, 0x5a464, 0x5a49c, 0x5a4ac) and 0x5a7dc
  (0x5bea4, 0x5bedc), and 0x6436c from 0x58da0 (0x5a518..0x5a5b0) and
  0x5c02c. These machines switch on r13 -0x76ec/-0x76ee/-0x76f0 and the button
  flags.

2023 (new):
- Setup list: 197 consecutive `bl` at 0x7da24 (same length as 2019; the 11
  chrono slots are taken by other modules).
- Frame loop: the same run, 11 `bl` at 0x552c0: 0x71550, 0x705e0, 0x634bc,
  0x70ebc, 0x5f2a4, 0x5f91c, 0x6b418, 0x5f5ec, 0x6805c, 0x61a04, 0x6f5e8. The
  0x6454c call is absent.
- Both lists are fixed-length `bl` runs, so they cannot grow in place. Plan: turn
  one existing `bl` into a `bl` to a trampoline in the new segment that calls
  the extra functions and then the original target.

The hard part: the chrono page is reached through branches inside the GUI
navigation state machines, which the 2023 build regenerated without those
cases. Hooks alone are not enough; the port also has to add the Settings ->
Chronometer transition and the chrono page's button handling into the 2023
navigation (patching the large functions or intercepting them at entry). The
2023 counterparts of 0x58da0 and 0x5a7dc are not located yet.

## Step 5: the navigation functions (old -> new)

Found by ranking functions on references to the GUI page-state bytes
(-0x76ec/-0x76ee/-0x76f0 old, -0x774c/-0x774e/-0x7750 new):

| role | 2019 | 2023 | size old/new |
|---|---|---|---|
| nav state machine A | 0x58da0 | 0x577f8 | 6616 / 6132 |
| nav state machine B | 0x5a7dc | 0x59050 | 6784 / 6364 |
| page renderer (largest) | 0x618d8 | 0x60314 | 4512 / 4544 (80% identical) |

The A/B pairing is by size, order and a masked-instruction similarity of 0.43
and 0.41; it is a good lead, not a proof. Confirm by comparing the r13 slots
each touches.

What the chrono touches in them: 0x62f84 and 0x6436c are not timers but the
Settings menu cursor handlers. 0x58da0 calls 0x62f84 at 0x5a3d8, 0x5a464,
0x5a49c, 0x5a4ac and 0x6436c at 0x5a518, 0x5a52c, 0x5a574, 0x5a5a0, 0x5a5b0;
0x5a7dc calls them at 0x5bea4, 0x5bedc (0x62f84) and 0x5c02c (0x6436c).
That is about 15 call sites. The cursor wraps with `li r0,3` (four rows:
Preferences, Chronometer, Service and one more), so the 2023 machines wrap at
one fewer, and the port has to change those wrap constants and add the calls.
Gates seen: a long press (-0x763a > 0x3e8), button flags -0x7638/-0x7637.

## Step 6: transplant dry run (tools/transplant.py)

Copying old 0x62a78..0x64c00 (8584 bytes, 11 inits + the run functions):
- 92 internal branches and 106 conditional branches need no change (they are
  relative within the block).
- 84 calls to library helpers are all mapped; the float helpers 0x81040,
  0x81210, 0x81ed0 -> 0x813c0, 0x81590, 0x82250 (+0x380) and 0x602f4 -> 0x5ecb0,
  0x608e8 -> 0x5f2a4 were added.
- Calls to functions with no 2023 match remain: 0x5f794 (3 sites; a page state
  machine on -0x76ed), 0x611a0, 0x6cac8, 0x71580 (an unrelated flag module),
  plus 0x9cd50 (own copy). Each is another generated module the chrono talks
  to, so each needs inspection: copy it, stub it, or find its 2023 form.
- 246 r13 references map through docs/r13-map.json; 246 do not (46 distinct
  offsets: chrono-private state, lap fields, the 0x121 slots (-0x74f8, -0x74fa)
  and GUI state bytes such as -0x76f2..-0x76f7, -0x76eb).
- 66 `lis 0x6001` and 22 `lis 0x11` sites reference the shared state struct
  (whose layout changed) and flash init tables (which must be copied).

## Step 7: how much of the block is really chrono

Fingerprinting each function in 0x62a78..0x64b34 against 2023:

- Present in 2023: 0x6436c (-> 0x61824, exact), 0x6488c (-> 0x62088, exact),
  0x6408c (-> 0x61538, 99% identical: one small change), and 0x64a80 (a tiny
  stub). These are generic menu machinery regenerated for 2023, not chrono
  code, so the navigation does not need new calls to 0x6436c.
- The 0x5f794 callee is the main-menu highlight machine (one-hot flags
  -0x76f2..-0x76f6 over -0x76ed), also generic; it exists in 2023 in some form
  and need not be copied.
- 0x62adc and 0x62f84 match nothing exactly. Best partners: 0x62adc ~ 0x61538
  (0.65), 0x62f84 ~ 0x5def4 (0.65) / 0x61824 (0.61). They are menu/cursor
  machines changed for the Settings menu (one row fewer). They are the ones to
  extend rather than copy.
- Chrono-only code (no counterpart, no near match): 0x632f4 (lap list, 600
  instructions), 0x64b34 (600 instructions, ends ~0x6549c, past my HI), 0x6454c
  (0x121 conversion, 183) and the init functions that set up their tables.
  That is roughly 1,400 instructions (5.5 KB), not the 8.5 KB first estimated.

The range in transplant.py should be reduced to those functions before the
rewrite counts mean anything.

## Step 8: transplant set narrowed; 0x62f84 against its 2023 partner

transplant.py now covers only the chrono-only functions 0x63290, 0x632f4, 0x6454c,
0x64ad0, 0x64b34 (6848 bytes): 80 conditional and 32 internal branches (no
change), 70 helper calls (all mapped), 181 mapped and 250 unmapped r13 refs
(52 distinct offsets), 58 `lis 0x6001` and 5 `lis 0x11` sites. External calls
left: 0x9cd50 (own copy), 0x71580, 0x741f8 and 0x743b8.

- 0x64b34 is mostly signal glue: it copies -0x74ae/-0x74af into -0x75fa/-0x75fb
  and calls 0x741f8 and 0x743b8 (modules that consume them), then more chrono
  logic. 0x741f8/0x743b8/0x71580 have no match in 2023 (0x743b8 sits right after
  the 0x6454c call in the 2019 frame loop, so it is probably chrono-adjacent
  too and must be inspected before deciding what to copy).
- 0x62f84 (old) is the 2023 function 0x61824 plus a tail. Stores compare as:
  both set the same four one-hot flags (-0x76f9..-0x76fc old,
  -0x7759..-0x775c new) and a state byte (-0x7766 old, -0x77c6 new) over four
  states, so the Settings cursor already has the four-state structure in 2023.
  What 2019 adds after that is chrono-only: the lap-history cursor
  (-0x77a7, wrap at 0x2b), the page-6 state and the exit to sub-screen 1.
  So 0x62f84 is not "one row different": it is the generic cursor (already in
  2023) followed by chrono logic, which can be copied as a separate tail.
- 0x5def4 is a similar five-flag variant (-0x775d), 0x577f8 is the other nav
  state machine; neither is the 0x62f84 partner.

## Step 9: the three external callees

All three are small leaf state machines (no calls) and none is chrono-only.

- 0x743b8 (116 insns): maps the mode-switch code -0x75fb (values 0..6) to a
  state byte -0x7609 (values 1..8). 2023 counterpart: 0x6f5e8, the last entry of
  the 2023 frame-loop run, with the same value sequence, state byte -0x762f.
- 0x741f8 (87 insns): sets one-hot bytes -0x7bd1..-0x7bd6 = 3 per -0x75fb code.
  2023 counterpart: 0x702a0 (similarity 0.56), one-hot bytes -0x7b24..-0x7b29,
  inputs -0x761f/-0x761e.
- 0x71580 (26 insns): small flag copy, 13 callers (the nav functions use it).
  No exact 2023 match found; it can be copied (it needs -0x7946, -0x756f,
  -0x7772, -0x77bc, -0x7b40 mapped) or matched by hand.

So the external calls resolve: 0x741f8 -> 0x702a0 and 0x743b8 -> 0x6f5e8 use the
2023 versions (their callers keep the same arguments), and 0x9cd50 and 0x71580 are
supplied by the port. No further modules are pulled in.

## Step 10: widget descriptors and their RAM init (first look)

- Settings menu items are 0xf8..0x108-byte descriptors. Layout seen in both
  images: [id<<16][class ptr (0x104ec0 old / 0xeee58 new)][0x0fffffff][0]
  [string-table ptr (0x10f344 / 0xf6694)][callback (0x51418 prefs, 0x51430
  chrono, 0x51448 service / 0x4fbbc, 0x4fbd4)][0x12c001c...][0x100][0x10100]
  [self pointers x4][x,y word (0x28006f = x 0x28, y 0x6f for chrono)]...
  Items: old prefs 0xee458 (y 0x54), chrono 0xee560 (y 0x6f), service 0xee658
  (y 0x8d); new prefs 0xd9e70 (y 0x54), service 0xd9f38 (y 0x73).
- Only the descriptors point at themselves. The parent does not hold a plain
  pointer to an item; how the page enumerates its items is not found yet.
- Each item also has three RAM state blocks. A flash table of
  {size, RAM address 0x4000xxxx, flash source} triples (old 0xee8a0.., new
  0xda360..; each item contributes sizes 0x14, 0x10 and 8) is copied to RAM by
  the init functions at startup (0x20830 loop over a table ended by a zero
  third word). Adding an item therefore also needs RAM for those blocks and
  table entries; the table is walked from constants in the init function, so
  growing it means relocating it and patching that function.
- Chrono page widgets: about 30 descriptors (menu item, page, activation,
  ON/OFF, last-50-laps, clear all, confirm, yes/no, 8 lap rows, time/max
  speed labels) at 0xee560..0xf6a80 in 2019. Each needs the same treatment:
  copy with string id remapping (+15), class pointer fix, callback fix, RAM
  blocks, init table entry, and its parent link.

Status: this is the least understood and largest part of the port. Next step
would be to find how the 2023 Settings page enumerates its children
(cursor-to-descriptor binding) before deciding whether descriptors can be
appended or the Settings page must be rebuilt.

## Step 11: is the 2019 image viable on a 2023 bike? (tools/cantab.py)

- Hardware init: the 304-instruction MCU/peripheral init (2023 0x8d844, 2019
  0x8d3ac) is byte-identical, so both builds target the same board setup.
- CAN RX tables: 2019 listens to 32 ids, 2023 to 37. Every 2019 id is still in
  2023. 2023 adds 0x147 (VCU Safety version broadcast), 0x480 (NFC keylock
  version), 0x483, 0x680 and 0x7ff. So the 2019 dash would miss at most the
  version displays and whatever 0x483/0x680/0x7ff carry (unknown).
- Handlers for the 28 shared ids with the same signature decode the same bytes.
  The 4 that differ: 0x100 (2023 reads one more byte, byte 5: a new signal
  the 2019 dash lacks), 0x200 (same bytes read, 2023 stores fewer signals: the
  2019 one reads a superset), 0x501 (PSU rails, different handling), 0x7e0
  (2023 handles more diagnostic reply bytes).
- Unknown: what the dash transmits (it sends 0x400, its software release) and
  whether a 2023 VCU or keylock checks it; the meaning of 0x100 byte 5 and of
  0x483/0x680/0x7ff; whether newer VCU firmware changed any signal's scaling.
- Verdict: nothing found that stops the 2019 image from running on a 2023
  bike. Expect missing features rather than failure. Only a bench test shows
  whether the VCU objects to the dash's identity.

## Step 12: tools/build.py (first version)

`make build` copies the chrono-only functions (0x63290, 0x632f4, 0x6454c, 0x64ad0, 0x64b34)
plus the two helpers with no 2023 twin (0x9cd50, 0x71580) into a new segment at 0xf7800
(7,120 bytes), retargets calls (internal, helper table, 2023 equivalents; the 0x9ccd4
error report becomes a nop), maps r13 offsets through docs/r13-map.json, and adds two
trampolines: one on the last bl of the setup list (0x7dd34, runs the two chrono inits
after the original call) and one on the frame-loop bl at 0x552e8 (runs the original
0x6f5e8, then the 0x121 conversion and the glue). The hooks and trampolines disassemble
as intended. 300 rewrites are logged in build/rewrites.txt.

It stops with 324 unresolved references, so it writes no image:
- 261 r13 references to offsets with no 2023 slot (chrono-private state);
- 58 `lis 0x6001` sites (chrono RAM: lap array, text buffers) not relocated;
- 5 flash-table/widget references (`lis 0x11`..) not ported.

Blockers found while looking at this:
- The r13 base is never set in the application (no lis/mr into r13 in the 0x20000
  or 0x21000 segments), so it comes from a bootloader and its value is unknown.
  Both images use only offsets up to about -0x7200 of the +-0x8000 window; free
  slots would be above that, but it cannot be confirmed that RAM exists there.
- 0x632f4 is called from four places (0x62e70, 0x62f08, 0x62fbc, 0x63204) in code
  not yet on the transplant list: more chrono-only page code is needed.
- Nothing yet makes the chrono page reachable (Settings entry and widget tree).
- Even if the build were forced, the result must not be flashed: the code would
  run on unallocated state.
