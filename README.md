# chimera-core-mamehome

Nine home systems of [MAME](https://github.com/mamedev/mame) as one
[Chimera](https://github.com/ToolAssisted-run/chimera) core, running in
miniBox's sandbox: the Atari 7800, the Intellivision, the Vectrex, the
Odyssey 2 (and Videopac), the Channel F, the Amstrad CPC (with the CPC+ and
the GX4000), the TI-83, the BBC Micro and the Funtech Super A'Can.

MAME is not forked: `extern/mame` is upstream at a pinned commit, built with
MAME's own build system for eleven driver files (`waterbox/drivers.txt`),
with a few small patches in `patches/`. Of that build only the libraries are
used. MAME's own frontend and its SDL layer are replaced by `waterbox/`: no
menus, no Lua, no threads, no host clock, no files written. A Chimera frame
is one turn of MAME's own machine loop, from one vertical blank of the
screen to the next.

## Machines

The Machine setting picks one, by MAME's name for it. The project keeps it
and the movie records it.

| System | Machines |
|---|---|
| Atari 7800 | `a7800` (NTSC), `a7800p` (PAL) |
| Intellivision | `intv`, `intv2`, `intvsrs` (Sears), `intvoice` (with IntelliVoice), `intvecs` (with the ECS and IntelliVoice) |
| Vectrex | `vectrex` |
| Odyssey 2 / Videopac | `odyssey2`, `videopac`, `videopacf` (C52), `videopacp` (G7400), `jopac` |
| Channel F | `channelf`, `channlf2` |
| Amstrad CPC | `cpc464`, `cpc664`, `cpc6128` and its French, Swedish and Spanish models, `cpc464p`, `cpc6128p`, `gx4000` |
| TI-83 | `ti83` (OS 1.08 by default; the BIOS setting chooses another) |
| BBC Micro | `bbca` (Model A), `bbcb` (Model B), `bbcbp` and `bbcbp128` (B+ 64K and 128K), `bbcm` (Master 128) |
| Super A'Can | `supracan` |

## What a project needs

- **The game**: a cartridge, or for a CPC a disk (`.dsk`), a tape (`.cdt`,
  `.wav`) or a snapshot (`.sna`); for a BBC Micro a disc (`.ssd`, `.dsd`) or
  a tape (`.uef`). Each file goes into the first of the
  machine's slots or drives that takes its kind. A CPC's disks are one list
  for its first drive (see Disks). The Vectrex and the Channel F also start with no
  cartridge (Mine Storm, and the Channel F's built-in games). For the TI-83,
  a program or group file (`.83p`, `.83g`): the core sends it over the link
  cable three seconds after power-on, as TI's link software does, and again
  until the calculator takes it, so the movie only has to switch the
  calculator on (ON) and run the program (PRGM, ENTER, ENTER).
  For the Super A'Can, a cartridge (`.bin`), dumped as MAME's software
  list has it (each 16-bit word with its low byte first). Super Light Saga
  is two chips: join them into one file, the 2 MB chip (16007.0) first and
  the 1 MB chip (08007.1) after it.
- **Firmware**: the machine's own ROMs, with the contents MAME expects. The
  Firmware page asks for the ones the chosen machine needs, and the core
  checks each before the machine is built. The GX4000, the CPC464+ and the
  CPC6128+ need none. The Odyssey 2's character ROM (`charset_i8244.bin`) is
  a chip's own ROM that MAME keeps as a file: it is asked for too, and so
  is the Super A'Can's lockout chip ROM (`umc6650.bin`, 16 bytes) beside
  its three internal ROMs (`internal_68k.bin`, `internal_6502_1.bin`,
  `internal_6502_2.bin`).
- **Save data** (optional): the files Export Save Data wrote. A Super
  A'Can cartridge's save memory is `cartslot.nv`.

The package carries no ROM.

## Controls

Each machine has its own controls, named after MAME's: `P1 Up`,
`P1 Button 1`, and the driver's own names where it has them (`P1 Push Down`
on the Channel F, `P1 Upper` and the keypad's `P1 1` to `P1 Enter` on the
Intellivision, `Reset`, `Select` and `Pause` on the 7800, every key of a
CPC's or a BBC Micro's keyboard). Where one machine has two of the same controller (the
Intellivision's hand controllers), the left one is P1.

An analog control (the Vectrex's sticks, the Intellivision's disc in analog
mode) is an axis: 0 is where it rests, and it goes as far each way as the
machine's control does. A mouse or a trackball takes the value as its
movement this frame.

Lag frames are counted: a frame in which the machine read none of its
controls.

## Disks

A machine with a disk drive (the CPC664, the CPC6128 and its models, the
CPC+, the BBC Micro) has three controls of the core's own after its keyboard: Next Disk and
Previous Disk put the next or the previous disk of the project's list into
drive A (round the end of the list), and Eject Disk leaves the drive empty.
It starts with the first disk in. What a program writes to a disk stays with
that disk when it comes out and goes back, and is part of a savestate; the
project's own files are never written. Export Save Data hands out each disk
the machine wrote to, under its own name, as an Extended DSK file; a new
project that takes it as its game starts with the disk as it was left. A
BBC Micro's disc (`.ssd`, `.dsd`) the machine wrote to is not handed out:
it is another format, which the core does not write yet.

## Super A'Can save memory

Six Super A'Can games keep their saves in 32 KB of battery-backed memory
on the cartridge. MAME's software list says which; the core carries that
list and finds a game by its file's SHA-1, so the cartridge file of one of
those games gets its memory. The Cartridge Save Memory setting gives 32 KB
to a game the list does not know (a translation, a homebrew) or takes the
memory away. The memory is part of the machine (savestates, rewind), Export
Save Data hands it out as `cartslot.nv`, and a project that takes that file
as save data starts with it. The finding by SHA-1 has not been tried on a
real game: there is none here.

## Settings

Besides the machine: its BIOS where MAME has more than one, and each switch
and set-up choice of the machine at MAME's default (the 7800's difficulty
switches, the Intellivision's disc as sixteen buttons or two axes, the
Vectrex's 3D Imager, a CPC's monitor and joystick port). They are part of
the machine: a movie needs the same values.

## Memory

- Each processor's address space is a bus (`maincpu` first).
- Each named block of the machine's memory, the RAM a processor's memory map
  declares, and the arrays a driver keeps its RAM in (the Intellivision's)
  are memory domains under MAME's names.

## Not there yet

- Only the GX4000 is tested on CI; the others are tested where their
  firmware is.
- The BBC Micro has not been run with its ROMs: the machines build and their
  controls, discs, tapes and firmware are declared, but no BBC Micro game has
  been tried.
- The Super A'Can has been run with its ROMs on a test cartridge only; no
  game has been tried. MAME marks its sound and graphics as imperfect, and
  its software list marks 8 of the 12 games as partly working and 4 as not
  working (Formosa Duel, Speedy Dragon, Super Taiwanese Baseball League,
  Rebel Star).

## Using it in Chimera

Chimera ships no cores and downloads nothing. Put the `.chimeraCore` package
in the `cores` folder beside Chimera's program; Tools > Core Manager... lists it. The
same file works on Linux and on Windows.

## Building

[docs/BUILDING.md](docs/BUILDING.md) has the instructions,
[docs/PLAN.md](docs/PLAN.md) what was decided and measured, and
[AGENTS.md](AGENTS.md) is the guide for an AI coding agent. In short:

```sh
waterbox/checkout-mame.sh                       # MAME at the pinned commit
waterbox/build-core.sh native                   # the reference
waterbox/build-package.sh -r <chimera>          # core.wbx and the package
CHIMERA_ROOT=<chimera> waterbox/run-gate.sh     # the tests
```

## Licence

The integration in this repository is MIT. MAME as a whole is GPL-2.0 or
later, and the package is distributed under it; `waterbox/package-licenses.json`
lists every component and its terms.
