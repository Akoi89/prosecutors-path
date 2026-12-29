#!/usr/bin/env python3
"""No picture label that was redrawn may still carry the fan's old words.

    python audits/audit_old_words.py <built rom> <fan rom> [--scores]

LABELS below is every old label of both label batches (the 1.11.6 one: rooms of the prison, the Zodiac floor, Gourd
Lake, room 1202, and the plan pictures of tools/plan_labels.PLAN_EDITS; and the names redrawn after it). Each is cut
out of the fan's own picture (its ink pixels and the one-pixel ring round them) and searched for everywhere in the
same picture of the built ROM, in any colour index, so a label left where it was, moved or recoloured is found.
A score of 1.000 is the fan's lettering pixel for pixel. SPRITE_LABELS does the same inside two sprite cells, and
OLD_ENTRIES refuses 1.11.6's entry where a fix has no old word to search for.

Exit 0: none found. 1: old words found (BAD lines). 2: it could not run, or a label could not be cut out of the fan's
picture (a table row that compares nothing is a failure, not a pass).
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import cv2
import numpy as np

import lz11
import plan_labels as pl
import props
import room_names as rn
from choice_strips import Idlocal, rom_file

LIMIT = 0.95          # fan labels left score 0.957 and up; the highest on redrawn pictures is printed by --scores
MIN_INK = 12

# (idlocal entry, cell, ink index, box (x0, x1, y0, y1) or None for the whole cell, old words)
LABELS = [
    (349, 0, 9, (50, 100, 45, 57), 'room 1202 office, in Japanese'),
    (349, 0, 9, (58, 91, 62, 70), '1202 room number, in Japanese'),
    (349, 0, 3, (58, 92, 90, 100), 'corridor, in Japanese'),
    (291, 0, 7, (92, 130, 83, 91), 'Hallway'),
    (294, 0, 9, (60, 94, 78, 86), 'Hallway'),
    (294, 0, 7, (63, 89, 55, 62), 'Block'),
    (300, 0, 9, (48, 86, 69, 77), 'Hallway'),
    (300, 0, 7, (44, 76, 40, 48), 'room A'),
    (300, 0, 7, (82, 114, 40, 48), 'room B'),
    (303, 0, 9, (48, 86, 69, 77), 'Hallway'),
    (303, 0, 7, (44, 76, 40, 48), 'room A'),
    (303, 0, 7, (82, 114, 40, 48), 'room B'),
    (306, 0, 9, (42, 74, 54, 61), 'room A'),
    (306, 0, 7, (97, 129, 54, 61), 'room B'),
    (306, 0, 7, (75, 113, 88, 96), 'Hallway'),
    (309, 0, 7, (20, 58, 65, 73), 'Hallway'),
    (309, 0, 9, (74, 110, 65, 75), 'Special'),
    (312, 0, 9, (75, 107, 54, 61), 'Court-'),
    (312, 0, 9, (75, 98, 65, 73), 'yard'),
    (315, 0, 9, (52, 100, 76, 86), 'Patio'),
    (318, 0, 9, (40, 112, 50, 61), 'Winter Palace'),
    (318, 0, 7, (38, 115, 93, 104), 'Fountain Patio'),
    (321, 0, 9, (52, 100, 75, 87), 'Patio'),
    (324, 0, 7, (38, 115, 93, 104), 'Fountain Patio'),
    (327, 0, 7, (38, 115, 93, 104), 'Fountain Patio'),
    (282, 0, 7, (28, 130, 18, 33), "President's Plane"),
    (285, 0, 9, (37, 115, 64, 73), 'Audience Area'),
    (282, 1, 4, None, 'Gourd Lake Park: Stage'),
    (285, 1, 4, (0, 95, 14, 24), 'Audience Area'),
    (294, 1, 4, None, 'Detention Center: Hallway'),
    (300, 1, 4, None, 'Prison: Hallway'),
    (303, 1, 4, None, 'Prison: Hallway'),
    (306, 1, 4, None, 'Prison: Workroom A'),
    (309, 1, 4, None, 'Prison: Special Cell'),
    (312, 1, 4, None, 'Prison: Courtyard'),
    (315, 1, 4, (0, 95, 2, 13), 'Zodiac Art Gallery:'),
    (315, 1, 4, (0, 95, 14, 24), 'Fountain Patio'),
    (318, 1, 4, (0, 95, 14, 24), 'Winter Palace'),
    # the names redrawn after 1.11.6
    (288, 1, 4, (0, 159, 0, 15), "President's Plane: Office"),
    (328, 0, 9, (38, 120, 74, 90), 'Meeting Room'),
    (337, 0, 9, (40, 112, 76, 90), 'Tower Plaza'),
    (337, 0, 13, (10, 52, 35, 44), 'Film Lot'),
    (337, 1, 4, (0, 95, 16, 31), 'Tower Plaza'),
    (340, 0, 9, (40, 112, 76, 90), 'Tower Plaza'),
    (340, 0, 13, (10, 52, 35, 44), 'Film Lot'),
    (340, 0, 13, (94, 150, 35, 44), 'Pick. Area'),
    (340, 1, 4, (0, 95, 16, 31), 'Tower Plaza'),
    (343, 0, 9, (36, 110, 63, 76), 'Temporary'),
    (343, 0, 9, (36, 110, 76, 89), 'Film Lot'),
    (343, 0, 7, (32, 68, 46, 57), 'Studio'),
    (343, 0, 7, (54, 122, 93, 102), 'Tower Plaza'),
    (343, 1, 4, (0, 159, 0, 15), 'Temporary Film Lot'),
    (346, 0, 7, (54, 97, 24, 36), 'Main Hall'),
    (352, 0, 7, (6, 45, 90, 101), 'Hallway'),
]

# (jpn/cutobj_local.bin entry, cell, ink index, box, old words): labels inside a sprite cell
SPRITE_LABELS = [
    (8, 1, 4, (181, 195, 64, 74), '15Kg 33lb'),
    (10, 0, 14, (5, 14, 5, 15), 'marker M (now T)'),
]

# Fixes where the fan's picture gives no old word to search for (a smudge, a palette order, letter spacing, a highlight
# patch, and wording that 1.11.6 drew itself over the fan's Japanese): the entry must not decode to what
# 1.11.6 held. (container, entry): sha256 of 1.11.6's decoded entry. This sees the whole old entry come back, not a
# part of the old fault drawn again in another way.
OLD_ENTRIES = {
    ('jpn/cutobj_local.bin', 4): '51f2a749e66369ee2942911dabe5bb706f609ba93b02bafb79fcac9ba488c65a',
    ('jpn/upcut_local.bin', 60): '3ad30ec2c548f6d66940e760ca6610c0fe7cccd427871a0712395df3975829e0',
    ('jpn/upcut_local.bin', 100): '8be79ad1a642c9090b6aae01f0bebe26a49a65f2c92a37d494608900d9d9d7fa',
    ('jpn/upcut_local.bin', 210): '9751af425126563f81bf25defe3f469a32e2c18434172a8cde441995d797a409',
    ('jpn/upcut_local.bin', 242): '6293a66227b5dc4afa7db9bf2362b1c27b8beb18728877a9a298df2f01a1a28d',
    ('jpn/upcut_local.bin', 276): '8b297ff512080ec70f7c12fe579506aafede5c8c77fddc442291136789ddb080',
    ('jpn/upcut_local.bin', 8): 'a30bb897224b3def4e8ca7af370106988ca01c6ed61ee0b0e2a615b57dd79d0e',
    ('jpn/upcut_local.bin', 9): '6b10ce58ccec5fb498435f53a448e3a14260025f07a7f6e8261f0db529642474',
    ('jpn/upcut_local.bin', 18): '42b9e79f0bdb3de27624a4ead5fef0dcabdee7133e3c2262c64fa269cc5574a2',
    ('jpn/upcut_local.bin', 19): 'f53faba6b421869a97c5c23b3b1335eb0fc878a11d2c4530c98402aac2632d41',
    ('jpn/logic_keyword_local.bin', 190): '4eb140105bede73d02593cc1fec5b9dd3ac78d688d9b4be4aeef8020e6a172ea',
    ('jpn/logic_keyword_local.bin', 231): 'c447f3df943b07cd4e84c459550194267ffdd2addeac62ba94c40e27876d4997',
    ('jpn/modelitemlocal.bin', 1): 'decd070052819de37722016dd2f5a88e1c31902291589c4bbe4a557fe8abe695',
}


# Places where the NEW wording (or a label that stays) holds the old letters: a hit at exactly these places is not an
# old label. The same word anywhere else in the picture, the old place included, is still reported.
ALLOWED = {
    ('upcut_local 36', 'Cell'): {(17, 72), (54, 72), (91, 72)},     # the three cells that stay "Cell"
    ('upcut_local 40', 'Offices'): {(83, 20)},                     # "Office / Area" (old: 80, 27)
    ('upcut_local 80', 'Offices'): {(83, 20)},
    ('upcut_local 82', 'Offices'): {(83, 20)},
    ('upcut_local 48', 'Prison'): {(200, 43)},                     # "Main Prison" (old: 188, 43)
    ('upcut_local 52', 'Prison'): {(200, 43)},
    ('upcut_local 102', 'Gardens'): {(110, 178)},                  # "Garden" (old: 107, 178)
}


def template(grid, ink, box, what):
    H, W = grid.shape
    x0, x1, y0, y1 = box if box else (0, W - 1, 0, H - 1)
    m = np.zeros(grid.shape, bool)
    m[y0:y1 + 1, x0:x1 + 1] = grid[y0:y1 + 1, x0:x1 + 1] == ink
    n = int(m.sum())
    if n < MIN_INK:
        raise ValueError('%s: only %d pixels of index %d in the fan picture' % (what, n, ink))
    ys, xs = np.nonzero(m)
    t = np.zeros((ys.max() - ys.min() + 3, xs.max() - xs.min() + 3), np.float32)
    t[ys - ys.min() + 1, xs - xs.min() + 1] = 1
    return t, (cv2.dilate(t, np.ones((3, 3), np.uint8)) - t).astype(np.float32)


def best(grid, tmpl, hits=None):
    """Highest (ink pixels of one index + ring pixels without it) / all, anywhere in grid. `hits`: a set that
    receives the (x, y) of every place scoring LIMIT or more."""
    ink, ring = tmpl
    ni, nr = float(ink.sum()), float(ring.sum())
    top = 0.0
    pad = max(ink.shape)
    for v in np.unique(grid[grid >= 0]).tolist():
        a = cv2.copyMakeBorder((grid == v).astype(np.float32), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
        hi = cv2.matchTemplate(a, ink, cv2.TM_CCORR)
        hr = cv2.matchTemplate(a, ring, cv2.TM_CCORR)
        res = (hi + (nr - hr)) / (ni + nr)
        top = max(top, float(res.max()))
        if hits is not None:
            ys, xs = np.nonzero(res >= LIMIT)
            hits.update((int(x) - pad, int(y) - pad) for x, y in zip(xs, ys))
    return top


def plan_olds(v):
    """The (ink, box, words) tuples the groups of a plan table remove: every 'old', also inside the title dicts."""
    if isinstance(v, dict):
        yield from plan_olds(v['old'] if 'old' in v else [x for k, x in v.items() if k != 'new'])
    elif isinstance(v, tuple) and len(v) >= 3 and isinstance(v[0], int) and isinstance(v[1], tuple) and isinstance(v[2], str):
        yield v[:3]
    elif isinstance(v, (list, tuple)):
        for x in v:
            yield from plan_olds(x)


def rows(rom, fan):
    """-> [(where, words, fan grid, built grid, ink, box)] for every label."""
    out = []
    idl, fidl = (Idlocal(rom_file(r, 'jpn/idlocal.bin')) for r in (rom, fan))
    for g, k, ink, box, words in LABELS:
        out.append(('idlocal %d c%d' % (g, k), words, pl._bundle(fidl, g).grid(k)[0], pl._bundle(idl, g).grid(k)[0], ink, box))

    up, fup = (pl.up_table(rom_file(r, 'jpn/upcut_local.bin')) for r in (rom, fan))
    for e in sorted(pl.PLAN_EDITS):
        seen = set()
        for ink, box, words in plan_olds(pl.PLAN_EDITS[e][0]):        # [1] is what stays
            if (ink, box) not in seen:
                seen.add((ink, box))
                out.append(('upcut_local %d' % e, words, pl.up_grid(fup[e]), pl.up_grid(up[e]), ink, box))

    cont, fcont = (rom_file(r, 'com/upcut.bin') for r in (rom, fan))
    out.append(('com/upcut 318', 'Main Hall', pl.up_grid(props.entry_decoded(fcont, 318)[0]),
                pl.up_grid(props.entry_decoded(cont, 318)[0]), 1, (104, 152, 36, 48)))

    def sprite(r):
        blob = Idlocal(rom_file(r, 'jpn/cutobj_local.bin')).blob(16)
        o = struct.unpack_from('<3I', blob, 0)
        grid, (bx, by) = pl.Bundle(blob[o[0]:o[1]], blob[o[2]:]).grid(pl.BOX16['cell'])
        px, py = pl.BOX16['origin'][0] - bx, pl.BOX16['origin'][1] - by
        w, h = pl.BOX16['size']
        return grid[py:py + h, px:px + w]

    def cell(r, e, c):
        blob = Idlocal(rom_file(r, 'jpn/cutobj_local.bin')).blob(e)
        o = struct.unpack_from('<3I', blob, 0)
        return pl.Bundle(blob[o[0]:o[1]], blob[o[2]:]).grid(c)[0]

    for e, c, ink, box, words in SPRITE_LABELS:
        out.append(('cutobj_local %d' % e, words, cell(fan, e, c), cell(rom, e, c), ink, box))

    a, b = sprite(fan), sprite(rom)
    for words, box in (('Costume', (0, 47, 9, 20)), ('Trunk', (0, 47, 21, 31))):
        out.append(('cutobj_local 16', words, a, b, 10, box))
    return out


def old_entries(rom):
    """-> BAD lines for the entries of OLD_ENTRIES that still decode to 1.11.6's bytes."""
    found = []
    for (path, e), sha in sorted(OLD_ENTRIES.items()):
        d = rom_file(rom, path)
        off, size = struct.unpack_from('<II', d, 8 * e)
        dec = lz11.decompress(d[off:]) if size & 0x80000000 else d[off:off + (size & 0x7FFFFFFF)]
        if hashlib.sha256(dec).hexdigest() == sha:
            found.append('BAD %s entry %d: it is still the one of 1.11.6' % (path, e))
    return found


def main():
    args = [a for a in sys.argv[1:] if a not in ('--scores', '--hits')]
    if len(args) != 2:
        print(__doc__)
        return 2
    try:
        rom, fan = (open(a, 'rb').read() for a in args)
        found, n = [], 0
        for where, words, fgrid, grid, ink, box in rows(rom, fan):
            t = template(fgrid, ink, box, '%s %r' % (where, words))
            own = best(fgrid, t)
            if own < LIMIT:
                raise ValueError('%s %r: its template scores %.3f on its own picture' % (where, words, own))
            hits = set()
            score = best(grid, t, hits)
            bad = sorted(hits - ALLOWED.get((where, words), set()))
            if '--hits' in sys.argv and hits:
                print('HITS', repr((where, words)), sorted(hits))
            n += 1
            if '--scores' in sys.argv:
                print('%.3f %-18s %s' % (score, where, words))
            if bad:
                found.append('BAD %s: %r is still there (%.3f)' % (where, words, score))
        found += old_entries(rom)
    except Exception as e:
        print('could not run: %s: %s' % (type(e).__name__, e))
        return 2
    if n < len(LABELS) + len(SPRITE_LABELS) + 20:
        print('could not run: only %d labels compared' % n)
        return 2
    print('\n'.join(found + ['%d old labels looked for and %d entries compared with 1.11.6, %d still there'
                            % (n, len(OLD_ENTRIES), len(found))]))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
