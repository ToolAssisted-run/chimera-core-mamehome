# The plan

This core is part of the owner's goal of 2026-10-12: every system BizHawk
runs, in Chimera. After the Commodore 64 (the VICE core), the systems BizHawk
runs on its own emulators were left: the Atari 7800, the Intellivision, the
Vectrex, the Odyssey 2, the Channel F, the Amstrad CPC and the TI-83. Each
needed an emulator chosen. This page says what was chosen and why, what was
measured, and what is not done.

## Why one MAME core for six systems

- **MAME emulates all of them**, and for most of them it is the reference:
  its 7800 driver is the one the A7800 emulator grew from; its Vectrex,
  Odyssey 2, Channel F and CPC drivers are maintained with the hardware's
  documentation in hand.
- **Chimera already runs MAME twice** (the arcade core and the X68000 core):
  how MAME is built for the sandbox, its patches (no host clock, no sound
  thread, the frontend told of every port read), and the frontend that
  replaces MAME's own are all proven. This core starts from the arcade core's
  files and changes what a home machine needs differently.
- **One package, many machines**, as ares and Genesis Plus GX are in
  Chimera: one `core.wbx` and a Machine setting, each machine with its own
  system id, controls and firmware.
- The alternatives were one small emulator a system (ProSystem, FreeIntv,
  vecx, O2EM, FreeChaF, Caprice32): six ports, six sets of traps, and for
  several of them a less exact machine than MAME's.

## What differs from the arcade core

- **Which machine**: the Machine setting, not the name of a rom set.
- **The game's files** go into the machine's own media devices (cartridge
  slot, disk drives, tape, snapshot) by their extensions, not into MAME's rom
  path.
- **Controls**: each machine its own list, named after MAME's (mame-driver.cpp
  says how), instead of one arcade panel of every control. The walk
  (`run-native --walk`) runs the same naming code over every machine without
  running any, and `gen-config.py` writes each machine's entry from it.
- **Firmware**: fixed per machine, so it is declared in the package (with
  the condition it is needed on: the machine, and for a BIOS's file the BIOS
  setting) and checked by MAME's audit before the machine is built.
- **Memory domains**: home machines often keep their RAM in a driver's own
  arrays (the Intellivision) or in RAM a memory map declares without naming
  it. Both are domains, beside MAME's named memory.
- **Hash files**: an Intellivision `.bin` cartridge has no header; MAME lays
  it out by its `intv.hsi` list, which the core carries as text (patch 0007).

## The pin

MAME 0cacb1a7 (2026-09-28), the commit the arcade and X68000 cores build, so
their patches apply unchanged. It moves with them.

## Machines

`waterbox/machines.txt`: 25 machines of the 67 the seven driver files
declare. Left out: prototypes and clones that add nothing (the Odyssey 3, the
Channel F's other licensed models), the KC Compact and the Aleste, and the TI
calculators other than the TI-83 (BizHawk has the TI-83 only).

## The TI-83's link cable

MAME emulates the TI-83 but cannot send it a program from a file; BizHawk
does it through the link cable, and so does this core (owner, 2026-10-15:
"Yes you should"). Patch 0008 adds a device on MAME's TI-8x link port
(`chimerafile`, chosen when the project has a `.83p` or `.83g`): the
computer's side of TI's silent link protocol (RTS, then ACK and DATA after
the calculator's CTS, then EOT), three seconds after power-on and again every
half second until the calculator takes it. Found on the way:

- MAME's TI-83 port read showed only the far side's pull-down on each line,
  not the calculator's own (the lines are wired-AND, and MAME's TI-85 read
  mixes both). The calculator's link routine waits for "my line low, the
  other released", never saw it, and took each bit by its 0.64-second
  timeout: a byte every 5 seconds. Patch 0010 reads the calculator's own
  pull-down too; a byte then takes half a millisecond.
- The calculator's ACK and CTS carry a length (11) and no data: only the
  commands that carry data take their length as data.
- A reply started the instant the calculator's last bit completes makes it
  time out waiting for both lines to go idle, and drop the transfer: each
  reply waits 5 ms.
- A TI-83 does not answer an EOT.

The default BIOS is OS 1.08, not MAME's 1.10: the newest whose ROM BizHawk
users have (the owner's folder has 1.02 to 1.08).

## Disks (owner, 2026-10-15: "Proceed with cpc swapping")

- Previous Disk, Next Disk and Eject Disk: controls of the core's own on
  every machine with a disk drive, after its MAME controls. A control acts
  when it goes down, at the start of the next frame, on MAME's own stack.
  All of the project's disks are one list for drive A (drive B stays
  empty), as the VICE core does for the 1541.
- Patch 0011: every file MAME opens for writing is a copy in memory of the
  file it names, and every later open of that name is the copy. Before it, a
  disk was write-protected in the sandbox (its files are read-only) and
  writable in the reference build, which wrote to the test's own files.
- Patch 0012: MAME cannot write the CPC's DSK format, so a disk's changes
  lived only in its in-memory image and were lost when it came out. A disk
  taken out is now kept, by its file's name, with any write still in
  progress put on it first, and putting it in again takes it back. It is
  kept changed or not: when the motor stops MAME clears "changed" after
  "writing back" a format it cannot write.
- A file AMSDOS saves is renamed from X.$$$ to X.BAS a few seconds after
  "Ready"; a disk taken out before that keeps X.$$$, as a real one would.
- Export Save Data (owner, 2026-10-15: "add export of changed disks as save
  data") hands out each disk the machine wrote to - in a drive or taken out
  - under its own name, as an Extended DSK file, after any NVRAM files.
  MAME reads but cannot write the CPC's DSK formats, so patch 0012 writes
  it: each track's sectors decoded from the disk's MFM cells by MAME's own
  scan, in the order they pass the head, with their IDs, and a deleted-data
  mark or a data CRC error in each sector's status bytes. A first decoder of
  my own misread the last sector of one track (a test that compares every
  sector with the original found it); the second follows MAME's scan and
  pairs each ID with its data across the index. Taking the disk back is a
  new project with it as the game, as the VICE core does.

## Measured (2026-10-15)

- MAME's libraries: about 5 minutes a flavor on 14 processors. `core.wbx` is
  67 MB.
- The test script: 77 passed, 0 failed, 0 skipped, with the local folders.
  - The package is what the walk gives (24 machines, 18 settings, 30
    firmware files), and Chimera's own package checks pass (18).
  - The GX4000, on a cartridge the test writes (`tests/make-cpr.py`): it
    runs and counts its frames; each of the 12 joystick controls clears its
    own bit of the keyboard matrix, the CPC's wiring (joystick 1 row 9,
    joystick 2 row 6, bits 0 to 5); no lag frame when it reads the
    joysticks, every frame a lag frame when it reads nothing.
  - The 7800 (PAL BIOS, a cartridge the test writes): P1's directions are
    SWCHA's high four bits and P2's its low four; each button of a
    two-button joystick sets its own TIA input and clears its player's fire
    input; Reset, Select and Pause are SWCHB's bits 0, 1 and 3.
  - The Odyssey 2 (a cartridge the test writes): each joystick read on the
    data bus, up, right, down, left and fire in bits 0 to 4.
  - The default key bindings name only keys Chimera sends (205 names).
  - The CPC6128 with two disks the test writes (tests/make-dsk.py): CAT
    (typed with tests/type-keys.py) reads disk ONE, then TWO after Next
    Disk; a program saved to ONE is still on it after Next Disk and
    Previous Disk; after Eject Disk CAT reads no directory; the swaps run
    the same in the reference, the sandbox and with a state saved and
    loaded every frame; the disk files given are never written. A planted
    fault (Next Disk putting the same disk back) failed two of these tests.
    After SAVE"X", Export Save Data hands out one.dsk and nothing else (and
    nothing after a run that wrote nothing, one.dsk too after the disk was
    swapped out); every sector of it but the directory track's is the
    original's, none with an error status; taken back as a game, CAT lists
    X.BAS; Chimera's engine (chimera-run --export-savedata) on a project
    whose movie types SAVE"X" exports the same bytes.
    On Windows, a project's Next Disk and CAT give Linux's picture.
  - The TI-83 (OS 1.08): a program file the test writes
    (tests/make-83p.py) goes over the link cable; its tokens and its
    catalogue entry are in RAM afterwards, and not without the file; ON,
    PRGM, ENTER, ENTER runs it (the screen shows 4242), and the same keys
    with no file change the screen differently.
  - For the GX4000, the Intellivision (Astrosmash), the Channel F (its
    built-in games), the Vectrex (Mine Storm), the 7800, the Odyssey 2 and
    the CPC6128 (BASIC, its keys pressed at random) and the TI-83: the
    sandbox gives the
    reference's digests every 50 frames under a wander over every control;
    a run without the wander differs; a state saved and loaded every frame,
    and a state moved to a new sandbox, change nothing.
  - The Intellivision with a firmware file taken out is refused, naming the
    file; its disc is sixteen buttons or two axes as its set-up switch says.
- Through Chimera's engine (chimera-run), as projects with movies: the
  GX4000 cartridge with P1 Up held reads its joystick row as held, and as
  free with an idle movie; Astrosmash with its firmware starts when the
  movie presses Enter.
- In Chimera's window (tests/run-frontend.sh, 4 passed): the GX4000
  cartridge runs 300 frames and its RAM is the headless runner's; the
  package's keys become Chimera's; the Intellivision without its firmware
  is refused, naming exec.bin; with the firmware in Chimera's configuration
  Astrosmash's RAM is the headless runner's.
- Windows (chimera-run.exe, cross-built from Chimera): the GX4000 project's
  RAM and picture, and the Astrosmash project's picture, are byte for byte
  Linux's.
- Two faults planted on purpose were caught: two controls swapped in the
  package (two tests failed), and two controls swapped in the core (the
  wiring test failed).

## Keyboards: their rows and their letters (2026-10-19, chimera#310)

MAME lists a keyboard's keys in the order its matrix is scanned, which on the
CPC put Cursor Up first and the letters far apart, and the letters a movie
writes for them were handed out in that order, so Cursor Left took the U and
the U key got a slash. Now:

- **Rows.** mame-driver.cpp orders a keyboard's keys by a physical layout
  when one covers at least nine in ten of its keys. There is one, the CPC's
  (the main block, with the keypad's f-keys at the end of each row); the
  CPC464, 664, 6128 and the Plus models use it. The AZERTY, Swedish and
  Spanish CPC6128s name their keys differently and keep MAME's order. The
  layout is chosen by the keys, not by machine name.
- **Letters.** gen-config.py first gives each key named by a single
  character its own ("U" is U, "1 !" is 1, "/ Question" is /, ". >" is >),
  then shares out the rest as before. A key whose name only starts with a
  letter ("U Grave") does not take that letter.
- **A name.** The CPC's key marked with an up arrow and a pound sign is its
  exponent key, not a cursor key: it was "Cursor Up Pound", it is "Up Arrow
  Pound". A movie that pressed it under the old name loses that key on replay;
  every other key keeps its name, and Chimera reads a movie by the names in
  its first line, so the new order costs nothing else.

The gate leg "keyboards" checks the letters of every machine and the CPC's
first row; it fails on the package made before this (105 keys without their
own letter).

## Firmware the owner's folder has

Every file the tested machines need matches MAME's: the Intellivision's
Executive ROM and GROM, the Channel F's three ROMs, the Vectrex's 8 KB ROM
(BizHawk's `VEC_Minestorm.vec`; BizHawk's 4 KB BIOS file is its second
half), the 7800's NTSC and PAL BIOSes, the Odyssey 2's BIOS and the 8244
video chip's character ROM (`charset_i8244.bin`, which BizHawk keeps in its
code), and the CPC464, CPC664 and CPC6128 ROMs with the disk ROM. The
owner's folder has no game for the 7800, the Odyssey 2 or the CPC, so the
tests write their own cartridges (tests/make-a78.py, tests/make-o2.py) and
the CPC runs BASIC. The TI-83's OS 1.02 to 1.08 match MAME's.

## The BBC Micro (2026-10-20, chimera#329, user-decided)

Chimera issue 329 asked for the BBC Micro. The owner decided to add it here
rather than build a core of its own: MAME emulates it in software, step by
step with its 6502, and this core already runs MAME's other home computers.
`waterbox/drivers.txt` adds MAME's three BBC driver files (`acorn/bbcb.cpp`,
`bbcbp.cpp`, `bbcm.cpp`; MAME's build finds their companion files), and
`machines.txt` offers the Model A, Model B, B+ 64K, B+ 128K and Master 128
as the system "BBC". Their discs (`.ssd`, `.dsd`), tapes (`.uef`), keyboard
and firmware (the MOS, BASIC, the disc filing system and the teletext
character ROM, under MAME's names) come from the walk, as for every machine.

- MAME names the BBC's keys in capitals (`SHIFT`, `RETURN`, `BREAK`), which
  the binding table did not know: they are bound by name like the CPC's,
  the red function keys on the number pad (the PC's F keys are Chimera's
  savestate keys) and BREAK on Home (F12 is Chimera's screenshot). The same
  table gave the Intellivision ECS keyboard's `SHIFT` its Shift.
- A disc the machine wrote to is handed out by Export Save Data only when it
  is a `.dsk`: the encoder (patch 0012) reads double-density tracks and
  writes the CPC's format, and the BBC's single-density `.ssd` would have
  left as something that is not its own format.
- The owner has no Acorn ROMs here and decided to publish untested
  ("Publish untested"): no BBC Micro has been booted. The test script runs
  the BBC's tests when `tests/roms-local/bbc` holds its firmware.

## Not done

- Chimera's window on Windows not tried (only its headless runner).
- The BBC Micro not run with its ROMs.

## 2026-10-21: every keyboard in rows, and two controllers kept apart (chimera#337)

Only the CPC 464's keyboard was in rows (chimera#310): its layout was by
key name, and the other CPC models, whose keys MAME names differently (the
6128's "Return", "Control", "f7"; the French AZERTY model's accented keys),
fell back to the order MAME scans the matrix in. So did the BBC Micro, the
Odyssey 2 and Videopac, the Intellivision ECS keyboard and the TI-83.

`controls_of` in `waterbox/mame-driver.cpp` now orders a keyboard (the keys
with no player) by:

- the Amstrads' matrix: a key's port (`kbrow.0` to `kbrow.9`) and bit, the
  same on every model, laid out as #310 laid out the 464 (the keypad at the
  end of each row). The French, Swedish and Spanish models follow it, and
  the 464 is unchanged;
- a layout by name: the BBC Micro's (its red function keys and BREAK on top,
  the Master's keypad after the main block) and the TI-83's (its keys from
  the top);
- otherwise the PC key MAME gives each key (its default code), along a PC
  keyboard's rows: the Odyssey 2 and Videopac, the ECS.

A controller's keypad (the Intellivision's, a player's) keeps MAME's order.
And when one player has two controls of one kind (the Amstrad's joystick and
the Cheetah 125 beside it, both "Up"), the controller MAME leaves unnamed
comes first and the named one after it, rather than the two interleaved.

Measured: a walk of the 102 machines of the build gives the same buttons as
before for every machine, in a new order for 83 (the keyboards, the CPC
464's two controllers); the package was regenerated from it and binds no
controller button twice. The gate: 77 passed, 1 skipped (the BBC's own
tests, no local folder), 1 failed only because its contract step found the
system's test runner; the contract tests run with Chimera's pass, 23 of 23. The
frontend tests pass, 4 of 4.

## The New Project window's note calls no firmware missing (2026-10-24)

The New Project window asks the core about a game before its Firmware page,
and gives it no firmware then. The note said every firmware file the machine
reads was "missing or wrong", and the next page found them all
(chimera#364: an Amstrad CPC664's cpc664.rom and cpcados.rom). The note for
the window now names the files the machine reads and says the Firmware page
asks for them; a file that is there but wrong is still said. What the core
says when a project's machine is built (Init) is unchanged: a missing file
there is missing. The arcade core already did this (mame_report_for_wizard).

Tested: the gate's new check "intv: the wizard's note names the firmware and
calls none missing" (an Intellivision folder without its GROM, asked as the
window asks) fails with the old note and passes with the new; the gate: 79
passed, 0 failed, 1 skipped (the BBC's own tests, no local folder).

## The BBC Micro's discs and tapes are in the game's slot (2026-10-30, chimera#422)

The README says a BBC Micro's game is a disc (`.ssd`, `.dsd`) or a tape
(`.uef`), but the game's slot in `file_slots.json` did not list those kinds.
Chimera's New Project window then offered them only under "All files", and
Chimera refused the project when it was made, since a file of a kind its
slot does not list is not taken. A person who picked a `.ssd` saw nothing
happen (chimera#422; Chimera now says why, in its own repository).

The slot now lists `.ssd`, `.dsd` and `.uef`. A new test in the test script
reads the kinds the README names for the game and checks each is in the
slot; with the old slot it fails, naming dsd, ssd and uef.

Not tried: a BBC Micro with its ROMs, as before (no Acorn ROMs here).

## The Super A'Can (2026-12-05, chimera#640, owner-decided)

Chimera issue 640 asked for the Funtech Super A'Can. The owner decided on
2026-12-05 to add it here. MAME's driver (`umc/supracan.cpp`, BSD-3-Clause)
is in the pinned MAME and marked as working since 2025-12-18, with its
sound and graphics marked imperfect. MAME's software list marks 8 of the
12 games as partly working and 4 as not working (Formosa Duel, Speedy
Dragon, Super Taiwanese Baseball League, Rebel Star).

- `drivers.txt` adds `umc/supracan.cpp` and `machines.txt` the machine
  `supracan` as the system "SuperACan". The package was generated again
  from the walk; only the Super A'Can's entries changed.
- **Firmware**: four files, from the walk: the console's three internal
  ROMs (`internal_68k.bin` 4 KB, `internal_6502_1.bin` and
  `internal_6502_2.bin` 8 KB each) and the lockout chip's 16-byte ROM
  (`umc6650.bin`), which MAME keeps as a file of the chip's own.
- **Controls**: MAME names the pad's buttons by what is printed on them
  ("P1 Button A", "P1 Joypad Up"), and its Start buttons as the console's
  ("1 Player Start"). The core now names an unnamed start button as its
  player's Start ("P1 Start"), beside that player's other buttons; no
  other machine of this core has one. The default keys are the SNES
  layout of Chimera's SNES cores (the A'Can pad has the SNES pad's
  buttons in the same places); the movie letters are the printed ones.
- **Cartridges**: a `.bin`, which MAME reads straight into its 16-bit
  words (a word's low byte first, as the software list's dumps are). Super
  Light Saga is two chips; the software list puts the 1 MB chip right
  after the 2 MB one, so one file of the two joined is the same cartridge.
- **Save memory**: see the next section (it was left out at first).

### The test cartridge

The machine needs a cartridge to start (MAME refuses it without one), and
the owner has no Super A'Can game, so `tests/make-acan.py` writes one. The
console's internal 68000 ROM checks a cartridge before it hands over to
it: 64 words at &2000 must be its own words at &954, and each of 20 rows
of 16 words after them is summed 15 times with weights of 1 to 16, some
negated, against 300 sums the ROM keeps. The script reads the ROM when the
test runs, copies the 64 words and solves each row's sums in whole numbers
(echelon form by column operations, then the solution moved near zero), so
nothing of the ROM is in this repository. Its program waits for each
vertical blank, counts the frames, reads both pads in MAME's direct mode
and puts the count mixed with the pads in palette entry 0, the backdrop.

Measured with the four ROMs from the owner's folder (their SHA-1s match
MAME's): the boot ROM starts the cartridge within 5 frames (115 frames
counted of 120); each of the 24 controls sets its own bit of the pad words
(P1 and P2: up, down, left, right, A, B, X, Y, L, R, Select, Start in bits
11, 10, 9, 8, 15, 14, 7, 6, 5, 4, 12, 13); no more than the 5 boot frames
are lag frames when the program reads the pads, and all 120 are when it
reads none; the sandbox gives the reference's digests every 50 frames under
a wander over every control, a run without the wander differs, and a state
saved and loaded every frame or moved to a new sandbox changes nothing;
without `umc6650.bin` the machine is refused, naming it. Two planted faults
were caught: one word of the checked block off by one (the boot ROM no
longer starts the cartridge: 5 tests fail, 0 frames counted), and the two
pads' words swapped in the program (the wiring test fails). The test
script's wiring helper stopped the whole script with a Python error when
the program's memory was not found; it now reports that test as failed.

The test script: 30 passed, 0 failed, 9 skipped (the other machines'
local folders, absent here), Chimera's package checks among them.

No Super A'Can game has been run.

## Super A'Can save memory (2026-12-06, chimera#640, owner-decided)

The owner decided on 2026-12-06 that the Super A'Can's cartridge save
memory goes in now, from MAME's list of each game's size, as the core
carries the Intellivision's list.

MAME gives a Super A'Can cartridge its battery-backed memory only when the
cartridge comes from its software list, whose entry says the size; a
cartridge from a file had none, its reads gave &FF and its writes went
nowhere. Six games of the list have it, all 32 KB: The Son of Evil,
Super Taiwanese Baseball League, Super Light Saga, Monopoly, Gambling Lord,
and Rebel Star.

- **The list**: `mame-sparse.txt` now checks out `hash/supracan.xml`, and
  build-core.sh writes `cart-nvram.inc` from it: each entry with an "nvram"
  data area, with the SHA-1 and place of each ROM chip. A list the sparse
  file names that is not checked out stops the build. `checkout-mame.sh`
  now applies the sparse file again to a checkout already at the pinned
  commit, so an older checkout gets the new file.
- **Patch 0014** (bus/supracan/slot.cpp): a cartridge from a file asks the
  frontend for its save memory's size and, if it has one, gets an "nvram"
  region beside its "rom" region, which MAME's cartridge code then uses as
  it does a software list's. The frontend gives the size of the list entry
  whose chips are all in the file at their places and whose ROM is as long
  as the file (so Super Light Saga's chips joined are that game).
- **The setting** Cartridge Save Memory (Super A'Can only): From MAME's list
  (the default), 32 KB, None. 32 KB is for a game the list does not know
  (a translation or a homebrew changes the SHA-1), and it is how the test
  cartridge gets save memory. The setting was my choice, not the owner's.
- **Patch 0013** (emu/diimage.cpp): a cartridge's battery memory is the
  frontend's save data, as an NVRAM device's already was. MAME read it from
  its nvram folder when the cartridge was loaded and wrote it back only when
  the machine stopped; now the frontend fills it from the project's save
  data file of the cartridge slot's name (`cartslot.nv`) and Export Save
  Data hands out what the memory holds at that moment. A save for a machine
  with no such memory is refused as before. The Atari 7800's cartridges
  with battery memory go through the same code and get the same handling.

Measured with the test cartridge, whose program now reads its save
memory's bytes 0 and 1 at power-on and then writes byte 1 plus one and &5A
to byte 0:

- With the setting at 32 KB, Export Save Data hands out `cartslot.nv`,
  32768 bytes: byte 0 &5A, byte 1 &00 (&FF plus one), the rest &FF.
- Given back as save data, the machine powers on with it (the program
  reads &5A and &00, against &FF and &FF without it), and its next export
  has byte 1 &01.
- The test cartridge with the setting at its default (MAME's list does not
  know it) and with None: no save memory (reads &FF) and nothing exported.
  A save given to it is refused, naming `cartslot.nv`.
- With the save memory, the sandbox gives the reference's digests every 50
  frames, and a state saved and loaded every frame, or moved to a new
  sandbox, changes nothing.
- Through Chimera's engine (chimera-run, projects with the setting): the
  export is the same bytes, and a project that takes it as save data
  exports byte 1 &01.
- A planted fault (the core ignoring the save data file it is given) failed
  two of these tests: the power-on bytes and the engine's round trip.
- Chimera's package checks first failed: the setting's two texts were in
  English only. They are now in each of the 25 other languages, translated
  by me (an AI model), as the other texts were; no speaker has read them.
- The test script: 40 passed, 0 failed, 9 skipped.

Not tried: the finding by SHA-1 on a real game's file (there is none
here), and the Atari 7800's battery cartridges with the new handling.

## The test script runs Chimera's turbo states check (2026-12-11)

Chimera's Turbo seek runs frames without drawing them
(`SetRenderingEnabled(0)`) and stores states on the way. Such a state must
be the same bytes as one stored after the same frames drawn, or TAStudio's
state history check reports it as bad. The owner decided that every core's
test script checks this (user-decided, 2026-12-10). This core already
passes: `SetRenderingEnabled` is ignored and MAME draws every frame.

`run-gate.sh` now runs `chimera-run --check-turbo-states 60,120,200` on the
GX4000 test cartridge's idle project in Chimera's engine (the cartridge
gives the border another colour every frame) and fails when a frame
differs. It ran against the published package of this commit
(nightly-2026-12-06, ed391499), through the gate's own lines with its
helpers, not the whole gate, which builds MAME twice: the same at all
three frames, states of 6,710,202 bytes, 3.3 s for the check's four runs.
With a stand-in `chimera-run` that reports a difference, the test failed;
the core itself was not broken on purpose, which needs a build.
