# Trying the 2019 dashboard image on a 2023 bike

Goal: get the chronometer back by running the stock 2019 image
(`ZNNR1A1B5MS000079-EN-034/2019-04-26_09_41_15_uc1P3Nuv_vt3_app.s19`) instead of porting it.
Nothing here has been run; `dash-flash` itself is unverified on hardware.

## What the images look like to the flasher

| | internal (type 1) | external (type 2) |
|---|---|---|
| 2023 | 881,196 bytes in 3 segments (0x20000, 0x21000, 0xa0200) | 12.4 MB |
| 2019 | 995,300 bytes in 5 segments (adds 0x112f60 and 0x113400) | 12.6 MB |

The erase command sends a fixed argument (`31 01 01 00 02 00 00 00 03 C4 64`)
for any image, as the reference tool does. The 2019 image's internal flash is
114 KB larger than 2023's, so whether the constant erases enough for it is
unconfirmed. If the first CRC check fails, stop and do not retry in a loop.

## Before anything

1. Use a dashboard you can replace. Do not flash the bike's only unit.
2. Keep the reference tool (EMSuite) on a PC as recovery.
3. `dash-flash --probe` must find the dashboard on the bike first.
4. Flash the **stock 2023 image** first with `dash-flash` (dry run, then real)
   and confirm it boots and reads data. That proves the flasher before the
   riskier image goes on. Keep that file for the way back.

## The test

1. Dry run: `dash-flash /<2019>.s19` (image check, packet plan, probe).
2. Flash it. Watch for the forced reset warnings and any CRC retries.
3. On the bench with the bike on, check: speed, battery, ride mode, warnings,
   the Settings menu (should list Chronometer), the lap list and mode-button laps.
4. Check the 2023-only things you rely on: version screens (0x147, 0x480),
   anything shown from 0x100 byte 5, 0x483, 0x680 and 0x7ff.
5. Watch for the VCU or keylock reacting to the dash (warnings, limp mode,
   no start). The dash sends 0x400 with its software release; whether anything
   checks it is unknown.

## Way back

Flash the stock 2023 image the same way. If the dashboard does not answer after
a failed flash, it has no application: use EMSuite and the dashboard's
bootloader route.

## What to record

Flasher log, whether the erase size sufficed, any CRC retries, timings
(LZRW compression on the S3), and everything above in step 3-5.
