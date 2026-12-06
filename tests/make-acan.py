#!/usr/bin/env python3
"""Writes a Super A'Can cartridge (.bin) for the core's tests. The program in
it is this file's own; the block the console's boot ROM checks is worked out
from that ROM when the test runs, so nothing of anyone's is in this file.

usage: make-acan.py <internal_68k.bin> <out.bin> [nopad]

The console starts in its internal 68000 ROM (internal_68k.bin, which MAME's
driver loads word-swapped, as it is dumped). After talking to its lockout
chip, that ROM checks the cartridge before it hands over to it:
  - the 64 words at &2000 must be the 64 words at &954 of the boot ROM;
  - each of the next 20 rows of 16 words (from &2080) is summed 15 times,
    each word times a weight of 1 to 16, some of them negated, and each sum
    must be the one the boot ROM keeps for it (a byte at &9D4 and a long at
    &B00 for each, 300 of each). This script solves those 15 sums for each
    row's 16 words; any solution passes.
It then maps the cartridge in and starts it at the address in its long at 4,
with the stack at the address in its long at 0.

The program (68000 machine code, hand-assembled below) runs with interrupts
off and, for ever:
  - waits for the vertical blank to start (bit 15 of &F00000) and counts the
    frames in the word at &FC0000;
  - reads each pad in MAME's "direct" mode (the words at &E80200 and
    &E80202, a held button reading 1) into the words at &FC0008 and &FC000A;
  - gives palette entry 0, the screen's backdrop, the count mixed with the
    pads, so the picture changes as it runs.
Before its loop it reads the cartridge's save memory (the byte at &EC0001 + 2n
is its byte n): byte 0 into the word at &FC000C and byte 1 into &FC000E, as
they were at power-on; then it writes byte 1 plus one back to byte 1, and
&5A to byte 0. A cartridge with no save memory reads &FF and keeps nothing.
&FC0030 holds "ACNT" (as the bytes of MAME's little-endian copy of the RAM
read it) once the program runs. Made with "nopad" it reads no pad, so every
frame is a frame that did not read its controls.

A cartridge file is word-swapped too: MAME reads a loose file straight into
its 16-bit words, so a word's low byte comes first.
"""
import sys
from fractions import Fraction


def bios_words(path):
    raw = open(path, "rb").read()
    if len(raw) != 0x1000:
        sys.exit("%s: %d bytes, not the 4096 of the console's internal ROM" % (path, len(raw)))
    be = bytearray(len(raw))
    be[0::2], be[1::2] = raw[1::2], raw[0::2]
    return bytes(be)


def weights(row, m):
    """The weights of the 16 words in the boot ROM's m-th sum over a row."""
    seed = (row * 15 + m) & 15
    out = []
    for i in range(16):
        c = ((seed + i) & 15) + 1
        if ((m * 16 + i) >> (m & 3)) & 1:
            c = -c
        out.append(c)
    return out


def targets(bios):
    """The 300 sums the boot ROM keeps, as signed numbers (each is 40 bits:
    a byte above a long)."""
    out = []
    for k in range(300):
        v = bios[0x9D4 + k] << 32 | int.from_bytes(bios[0xB00 + 4 * k:0xB04 + 4 * k], "big")
        out.append(v - (1 << 40) if v & (1 << 39) else v)
    return out


def solve_row(rows, sums):
    """16 words, each a signed 16-bit number, whose weighted sums are sums.
    Whole-number linear algebra: column operations bring the sums' weights
    to echelon form, which gives one whole-number solution and the
    whole-number moves that keep every sum (the kernel); the solution is
    then moved as near to zero as those moves allow."""
    n = len(rows[0])
    a = [list(r) for r in rows]
    u = [[int(i == j) for j in range(n)] for i in range(n)]   # columns: a * u stays the reduced a

    def colop(dst, src, k):    # column dst -= k * column src
        for r in a:
            r[dst] -= k * r[src]
        for r in u:
            r[dst] -= k * r[src]

    def swap(c1, c2):
        for r in a + u:
            r[c1], r[c2] = r[c2], r[c1]

    pivots = []   # (row, column)
    col = 0
    for r in range(len(a)):
        if col >= n:
            break
        while True:
            nz = [c for c in range(col, n) if a[r][c] != 0]
            if not nz:
                break
            c = min(nz, key=lambda c: abs(a[r][c]))
            swap(col, c)
            done = True
            for c in range(col + 1, n):
                if a[r][c]:
                    colop(c, col, a[r][c] // a[r][col])
                    if a[r][c]:
                        done = False
            if done:
                break
        if any(a[r][c] for c in range(col, n)):
            pivots.append((r, col))
            col += 1
    # forward substitution: the pivot columns' coefficients
    y = [0] * n
    for r, c in pivots:
        rest = sums[r] - sum(a[r][k] * y[k] for k in range(c))
        if rest % a[r][c]:
            sys.exit("the boot ROM's sums have no whole-number solution")
        y[c] = rest // a[r][c]
    for r in range(len(a)):
        if sum(a[r][k] * y[k] for k in range(n)) != sums[r]:
            sys.exit("the boot ROM's sums disagree with each other")
    w0 = [sum(u[i][k] * y[k] for k in range(n)) for i in range(n)]
    kernel = [[u[i][k] for i in range(n)] for k in range(col, n)]
    kernel = lll(kernel)
    # the nearest point of w0 + kernel to zero, by least squares, rounded,
    # then the points around it
    t = least_squares(kernel, [-x for x in w0])
    base = [round(x) for x in t]
    best = None
    for delta in neighbourhood(len(kernel), 3):
        words = list(w0)
        for k, vec in enumerate(kernel):
            f = base[k] + delta[k]
            words = [x + f * v for x, v in zip(words, vec)]
        if all(-0x8000 <= x < 0x8000 for x in words):
            size = max(abs(x) for x in words)
            if best is None or size < best[0]:
                best = (size, words)
    if best is None:
        sys.exit("no row of 16-bit words gives the boot ROM's sums")
    words = best[1]
    assert [sum(p * q for p, q in zip(r, words)) for r in rows] == list(sums)
    return words


def neighbourhood(dims, reach):
    if dims == 0:
        yield ()
        return
    for rest in neighbourhood(dims - 1, reach):
        for d in range(-reach, reach + 1):
            yield rest + (d,)


def dot(p, q):
    return sum(x * y for x, y in zip(p, q))


def least_squares(basis, target):
    """t minimising |target - sum t_k basis_k|, exactly."""
    k = len(basis)
    g = [[Fraction(dot(basis[i], basis[j])) for j in range(k)] + [Fraction(dot(basis[i], target))] for i in range(k)]
    for c in range(k):
        p = next(i for i in range(c, k) if g[i][c] != 0)
        g[c], g[p] = g[p], g[c]
        g[c] = [x / g[c][c] for x in g[c]]
        for i in range(k):
            if i != c and g[i][c] != 0:
                f = g[i][c]
                g[i] = [x - f * y for x, y in zip(g[i], g[c])]
    return [g[i][k] for i in range(k)]


def lll(basis, delta=Fraction(3, 4)):
    """The textbook Lenstra-Lenstra-Lovasz reduction, exactly: short, nearly
    orthogonal moves."""
    b = [list(v) for v in basis]
    k = len(b)
    if k < 2:
        return b

    def gram_schmidt():
        bs, mu = [], [[Fraction(0)] * k for _ in range(k)]
        for i in range(k):
            v = [Fraction(x) for x in b[i]]
            for j in range(i):
                mu[i][j] = Fraction(dot(b[i], bs[j])) / dot(bs[j], bs[j])
                v = [x - mu[i][j] * y for x, y in zip(v, bs[j])]
            bs.append(v)
        return bs, mu

    bs, mu = gram_schmidt()
    i = 1
    while i < k:
        for j in range(i - 1, -1, -1):
            q = round(mu[i][j])
            if q:
                b[i] = [x - q * y for x, y in zip(b[i], b[j])]
                bs, mu = gram_schmidt()
        if dot(bs[i], bs[i]) >= (delta - mu[i][i - 1] ** 2) * dot(bs[i - 1], bs[i - 1]):
            i += 1
        else:
            b[i], b[i - 1] = b[i - 1], b[i]
            bs, mu = gram_schmidt()
            i = max(i - 1, 1)
    return b


def program(nopad):
    """The program at &400: (68000 code, big-endian words)."""
    w = []

    def op(*words):
        w.extend(words)

    op(0x46FC, 0x2700)                      # move.w #$2700,sr
    op(0x41F9, 0x00FC, 0x0000)              # lea $fc0000,a0
    op(0x43F9, 0x00F0, 0x0000)              # lea $f00000,a1
    op(0x217C, 0x4341, 0x544E, 0x0030)      # move.l #$4341544e,$30(a0): "ACNT" in MAME's copy
    op(0x4290)                              # clr.l (a0)
    op(0x42A8, 0x0008)                      # clr.l 8(a0)
    op(0x45F9, 0x00EC, 0x0001)              # lea $ec0001,a2: the save memory's byte 0
    op(0x7000, 0x1012)                      # moveq #0,d0 / move.b (a2),d0
    op(0x3140, 0x000C)                      # move.w d0,12(a0): byte 0 at power-on
    op(0x7000, 0x102A, 0x0002)              # moveq #0,d0 / move.b 2(a2),d0
    op(0x3140, 0x000E)                      # move.w d0,14(a0): byte 1 at power-on
    op(0x5200)                              # addq.b #1,d0
    op(0x1540, 0x0002)                      # move.b d0,2(a2): byte 1 plus one
    op(0x14BC, 0x005A)                      # move.b #$5a,(a2): byte 0
    loop = len(w)
    op(0x4A51, 0x6BFC)                      # w1: tst.w (a1) / bmi w1: out of the vertical blank
    op(0x4A51, 0x6AFC)                      # w2: tst.w (a1) / bpl w2: until the next one starts
    op(0x5250)                              # addq.w #1,(a0)
    op(0x3010)                              # move.w (a0),d0
    if not nopad:
        op(0x3239, 0x00E8, 0x0200)          # move.w $e80200,d1: pad 1
        op(0x3141, 0x0008)                  # move.w d1,8(a0)
        op(0xB340)                          # eor.w d1,d0
        op(0x3239, 0x00E8, 0x0202)          # move.w $e80202,d1: pad 2
        op(0x3141, 0x000A)                  # move.w d1,10(a0)
        op(0xE359)                          # rol.w #1,d1
        op(0xB340)                          # eor.w d1,d0
    op(0x33C0, 0x00F0, 0x0200)              # move.w d0,$f00200: palette entry 0
    back = (loop - (len(w) + 1)) * 2
    op(0x6000, back & 0xFFFF)               # bra.w loop
    return w


def build(bios, nopad):
    rom = bytearray(b"\xff" * 0x10000)

    def put(addr, words):
        for i, x in enumerate(words):
            rom[addr + 2 * i:addr + 2 * i + 2] = x.to_bytes(2, "big")

    put(0, [0x00FD, 0x0000, 0x0000, 0x0400])     # the stack (top of work RAM), the start
    # every other vector to an RTE at &3F0
    for v in range(2, 256):
        put(4 * v, [0x0000, 0x03F0])
    put(0x3F0, [0x4E73])
    put(0x400, program(nopad))
    # the boot ROM switches the high window to the cartridge while it runs
    # from it, at &F80604; the instruction it is on then is JMP (A0)
    put(0x620, [0x4ED0, 0x4ED0])
    rom[0x2000:0x2080] = bios[0x954:0x9D4]
    sums = targets(bios)
    for row in range(20):
        words = solve_row([weights(row, m) for m in range(15)], sums[row * 15:row * 15 + 15])
        put(0x2080 + 32 * row, [x & 0xFFFF for x in words])
    # word-swapped, as MAME reads a loose cartridge file
    out = bytearray(len(rom))
    out[0::2], out[1::2] = rom[1::2], rom[0::2]
    return bytes(out)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    nopad = len(sys.argv) > 3 and sys.argv[3] == "nopad"
    rom = build(bios_words(sys.argv[1]), nopad)
    open(sys.argv[2], "wb").write(rom)
    print("%s: %d bytes%s" % (sys.argv[2], len(rom), " (no controls read)" if nopad else ""))


if __name__ == "__main__":
    main()
