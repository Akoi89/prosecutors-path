# -*- coding: utf-8 -*-
"""Tests for the leftover fan wording redrawn after 1.11.6: the names class of tools/plan_labels.py (idlocal 282 to 352,
the Costume Trunk sprite, the weight plate of cutobj_local 8 and "Orphanage" of com/upcut 318), the T marker of tools/marker_letters.py the "Tower" words of tools/bigg_detect.py and findings 5 to 8 of the
1.11.6 content audit.
    python tools/test_picture_names.py <fan rom> <1.11.6 rom> [dump folder]
Every check below is run twice: it must FAIL on the 1.11.6 entry and PASS on the redrawn one. It also counts the pixels
changed inside and outside the label boxes (outside must be 0) and holds the stored sizes to bufcheck's bounds.
No ROM is written."""
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bigg_building as bb
import bigg_detect as bd
import bufcheck
import gfx_views
import lz11
import props
import marker_letters as ml
import plan_labels as pl
import room_names as rn
from choice_strips import Idlocal, rebuild, rom_file

# (entry, cell, ink, old label: text and box in the 1.11.6 grid, new words, face)
LABELS = [
    (282, 0, 7, "President's Plane", (28, 130, 18, 33), ['Presidential Plane'], 'own282'),
    (288, 1, 4, "President's", (0, 159, 0, 15), ['Presidential Plane: Office'], 'strip'),
    (328, 0, 9, 'Meeting Room', (38, 120, 74, 90), ['Committee', 'Chamber'], 'big'),
    (337, 0, 9, 'Tower Plaza', (40, 112, 76, 90), ['Plaza'], 'big'),
    (337, 0, 13, 'Film Lot', (10, 52, 35, 44), ['Empty', 'Lot'], 'big'),
    (337, 1, 4, 'Tower Plaza', (0, 95, 16, 31), ['Bigg Building: Plaza'], 'strip4'),
    (340, 0, 9, 'Tower Plaza', (40, 112, 76, 90), ['Plaza'], 'big'),
    (340, 0, 13, 'Film Lot', (10, 52, 35, 44), ['Empty', 'Lot'], 'big'),
    (340, 0, 13, 'Pick. Area', (94, 150, 35, 44), ['Disposal'], 'wedge'),
    (340, 1, 4, 'Tower Plaza', (0, 95, 16, 31), ['Bigg Building: Plaza'], 'strip4'),
    (343, 0, 9, 'Temporary', (36, 110, 63, 76), ['Empty Lot'], 'big'),
    (343, 0, 7, 'Studio', (32, 68, 46, 57), ['Trailer'], 'big'),
    (343, 0, 7, 'Tower Plaza', (54, 122, 93, 102), ['Plaza'], None),        # the fan's own "Plaza" stays
    (343, 1, 4, 'Temporary Film Lot', (0, 159, 0, 15), ['Bigg Building: Empty Lot'], 'strip'),
    (346, 0, 7, 'Main Hall', (54, 97, 24, 36), ['Orphanage'], 'big'),
    (352, 0, 7, 'Hallway', (6, 45, 90, 101), ['Corridor'], 'wedge'),
]
# the label boxes, (x0, x1, y0, y1) inclusive, per entry and cell: nothing outside them may change
BOXES = {
    (282, 0): [(30, 122, 19, 31)],
    (288, 1): [(8, 159, 0, 15)],
    (328, 0): [(38, 110, 74, 96)],
    (337, 0): [(40, 112, 76, 90), (10, 56, 21, 45)],
    (337, 1): [(0, 95, 0, 31)],
    (340, 0): [(40, 112, 76, 90), (10, 56, 21, 45), (97, 146, 34, 46)],
    (340, 1): [(0, 95, 0, 31)],
    (343, 0): [(36, 112, 63, 90), (32, 68, 45, 58), (54, 92, 92, 103)],
    (343, 1): [(0, 159, 0, 15)],
    (346, 0): [(47, 105, 23, 38)],   # "Orphanage" is wider than "Main Hall": centred on it, over plain ground
    (352, 0): [(6, 46, 89, 102)],
}
NEW_ENTRIES = (282, 288, 328, 337, 340, 343, 346, 352)


def plate_and_orphanage(fan, old, dumpdir):
    """The weight plate (cutobj_local 8) and "Orphanage" (com/upcut 318)."""
    print('weight plate (cutobj_local 8)')
    old_co, fan_co = rom_file(old, 'jpn/cutobj_local.bin'), rom_file(fan, 'jpn/cutobj_local.bin')
    new_co = pl.patch_plate8(old_co)
    tile = pl.PLATE8['tile']

    def bundle(co):
        b = Idlocal(co).blob(8)
        o = struct.unpack_from('<3I', b, 0)
        return pl.Bundle(b[o[0]:o[1]], b[o[2]:])

    Bo, Bn = bundle(old_co), bundle(new_co)
    users = [k for k, c in enumerate(Bo.cells) if any(p['tile'] == tile for p in c)]
    if users != list(range(1, 18)):
        raise SystemExit('FAILED: the weight piece is in cells %s' % users)

    def piece(B, k):
        g, (bx, by) = B.grid(k)
        p = [p for p in B.cells[k] if p['tile'] == tile][0]
        x, y = p['x'] - bx, p['y'] - by
        return g[y:y + p['h'], x:x + p['w']], (x, y), p['pal']

    jp_path = os.path.join(dumpdir, 'ds_jp', 'jpn', 'cutobj_local.bin')
    if not os.path.isfile(jp_path):
        print('  SKIPPED: no Japanese dump (%s), the plate is not compared with the Japanese picture' % jp_path)
    else:
        jp_co = open(jp_path, 'rb').read()
        Bj = bundle(jp_co)

        def rgb(co, g, bank):
            c = Idlocal(co)
            blobs = [c.blob(i) if c.ents[i][0] else b'' for i in range(c.n)]
            pal = np.array(gfx_views.palette_of(blobs, 8, 'after')[1], np.int64)[:, :3]
            return pal[bank * 16 + np.where(g < 0, 0, g)] * (g[..., None] >= 0)

        def check(B, co):
            for k in users:
                a, _xy, bank = piece(B, k)
                j, _xy2, jbank = piece(Bj, k)
                x0, x1, y0, y1 = pl.PLATE8['clear']          # the plate area, less the rope end drawn over it (OBJ tile 5):
                m = np.zeros(a.shape, bool)                  # the fan's rope is another colour and is left as it is
                m[y0:y1 + 1, x0:x1 + 1] = True
                me = [p for p in B.cells[k] if p['tile'] == tile][0]
                for o in B.cells[k][:B.cells[k].index(me)]:
                    ox, oy = o['x'] - me['x'], o['y'] - me['y']
                    m[max(oy, 0):max(oy + o['h'], 0), max(ox, 0):max(ox + o['w'], 0)] = False
                n = int((rgb(co, a, bank) != rgb(jp_co, j, jbank))[m].any(axis=1).sum())
                if n:
                    return 'cell %d: %d pixels of the plate area differ from the Japanese' % (k, n)
            return None

        expect('cutobj_local 8 cells 1-17: blank plate', lambda x: check(*x), (Bo, old_co), (Bn, new_co))
    cells = n_in = n_out = 0
    for k in range(len(Bo.cells)):
        a, b = Bo.grid(k)[0], Bn.grid(k)[0]
        diff = a != b
        if not diff.any():
            continue
        cells += 1
        _g, (x, y), _bank = piece(Bo, k)
        x0, x1, y0, y1 = pl.PLATE8['clear']
        m = inside(a.shape, [(x + x0, x + x1, y + y0, y + y1)])
        n_in += int((diff & m).sum())
        n_out += int((diff & ~m).sum())
    print('  %d cells differ: inside %d, outside %d (plate box of the weight piece)' % (cells, n_in, n_out))
    if n_out or cells != 17:
        raise SystemExit('FAILED: the plate edit is not the 17 cells of the weight')
    for n, co in (('1.11.6', old_co), ('new', new_co), ('fan', fan_co)):
        x = bufcheck._extents(bufcheck._table(co), len(co))[8]
        print('  %-6s stored %d, decoded %d' % (n, x[1] - x[0], len(Idlocal(co).blob(8))))
    bufcheck.check_markers(new_co, fan_co)

    print('Orphanage (com/upcut 318)')
    old_up, fan_up = rom_file(old, 'com/upcut.bin'), rom_file(fan, 'com/upcut.bin')
    new_up = pl.patch_hall318(old_up)
    a = pl.up_grid(props.entry_decoded(old_up, 318)[0])
    b = pl.up_grid(props.entry_decoded(new_up, 318)[0])
    face = pl._map_face_names()
    was = rn.ink_mask(a, 1, (104, 152, 36, 48))

    def check(g):
        if find(g, 1, was):
            return '"Main Hall" is still there'
        if not find(g, 1, rn.layout(face, 'Orphanage', 0, 20)[0]):
            return '"Orphanage" is missing'
        return None

    expect('com/upcut 318: Main Hall -> Orphanage', check, a, b)
    ys, xs = np.nonzero(b == 1)
    near = (xs >= 90) & (xs <= 170) & (ys >= 34) & (ys <= 52)
    centre = (xs[near].min() + xs[near].max()) / 2.0
    ys0, xs0 = zip(*[(y, x) for x, y in was])
    print('  centre of the lettering: "Main Hall" %.1f, "Orphanage" %.1f' % ((min(xs0) + max(xs0)) / 2.0, centre))
    if abs(centre - (min(xs0) + max(xs0)) / 2.0) > 2:
        raise SystemExit('FAILED: "Orphanage" is not centred within 2 px')
    diff = a != b
    m = inside(a.shape, [(100, 157, 34, 50)])
    print('  pixels: inside %d, outside %d (box x 100..157, y 34..50)' % (int((diff & m).sum()), int((diff & ~m).sum())))
    if (diff & ~m).any():
        raise SystemExit('FAILED: com/upcut 318 changed outside its box')
    t = props.table(old_up)
    start, end = props.extents(t, len(old_up))[318]
    exact = len(lz11.compress_exact(props.entry_decoded(new_up, 318)[0]))
    plain = len(lz11.compress(props.entry_decoded(new_up, 318)[0]))
    print('  stored: slot %d, compress_exact %d, compress %d, decoded %d' % (end - start, exact, plain,
          len(props.entry_decoded(new_up, 318)[0])))
    bufcheck.check_signs('com/upcut.bin', new_up, fan_up)
    print('  bufcheck checks j and s accept the new files')


def audit_findings(fan, old, dumpdir):
    """Findings 5 to 8 of the 1.11.6 content audit (upcut_local 8, 18, 60 and 276, logic_keyword_local 231), and where the
    four one-line title strips start."""
    import cg_art
    import item_pics as ip
    import logic_cards as lc
    import logic_font
    from nitro import nclr
    old_up, fan_up = Idlocal(rom_file(old, 'jpn/upcut_local.bin')), Idlocal(rom_file(fan, 'jpn/upcut_local.bin'))

    def lum(c, e):
        pal = list(nclr(c.blob(e + 1)))
        pal = np.array(pal + [(0, 0, 0)] * (256 - len(pal)), np.float64)
        return pal[ip.pic_grid(c.blob(e))] @ np.array((0.299, 0.587, 0.114))

    print('grey smudge after "Rook" (upcut_local 8 and 18)')
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'in.bin')
        open(src, 'wb').write(rom_file(old, 'jpn/upcut_local.bin'))
        out = cg_art.build(src, dumpdir, os.path.join(tmp, 'out'), only={8, 18})[0]
        art = Idlocal(open(out, 'rb').read())
    for e in (8, 18):
        def check(c, e=e):
            dark = int((lum(c, e)[32:37, 41:43] < 235).sum())
            return None if not dark else '%d grey pixels right of the "k"' % dark

        expect('upcut_local %d: no smudge after "Rook"' % e, check, old_up, art)

    base = rebuild(rom_file(old, 'jpn/upcut_local.bin'), {e: fan_up.blob(e) for e in (60, 61, 66, 67, 276, 277)}, lz=(66, 276))
    new_up = Idlocal(ip.patch_upcut(base, rom_file(fan, 'jpn/upcut_local.bin'), None, ('breaker', 'chess'), dumpdir)[0])
    print('breaker panel (upcut_local 60)')

    def yard(c):
        xs = np.nonzero(lum(c, 60)[6:11, 224:256] <= ip.BREAKER_PAPER)[1] + 224
        return None if xs.min() >= 230 and xs.max() <= 252 else 'the right-hand plate is lettered from x %d to %d' % (xs.min(), xs.max())

    def high(c):
        n = int((lum(c, 60)[11:14, 151:199] <= ip.BREAKER_PAPER).sum())
        return None if n == 0 else '%d pixels of a second line under "HIGH VOLTAGE"' % n

    def cameras(c):
        return None if np.array_equal(ip.pic_grid(c.blob(60)), ip.paint_breaker(
            ip.pic_grid(fan_up.blob(60)), np.array(list(nclr(fan_up.blob(61))), np.float64))) else 'the three plates are not as drawn'

    expect('upcut_local 60: "YARD", whole on the screen', yard, old_up, new_up)
    expect('upcut_local 60: "HIGH VOLTAGE" on one line', high, old_up, new_up)
    expect('upcut_local 60: all three plates', cameras, old_up, new_up)
    a, b = ip.pic_grid(fan_up.blob(60)), ip.pic_grid(new_up.blob(60))
    boxes = [p['wipe'] for p in ip.BREAKER]
    out_ = int(((a != b) & ~inside(a.shape, boxes)).sum())
    print('  pixels changed outside the three plates: %d' % out_)
    if out_:
        raise SystemExit('FAILED: the breaker panel changed outside its plates')

    print('letters under the chess board (upcut_local 276)')
    row = ip.UPCUT_SWAPS[276]['keep_row']

    def letters(c):
        g = ip.pic_grid(c.blob(276))
        n = int((ip.keep_fan_row(g, ip.pic_grid(fan_up.blob(276)), row) != g).sum())
        return None if not n else 'the row differs from the fan\'s at %d pixels' % n

    expect('upcut_local 276: the fan\'s row "d e f g h"', letters, old_up, new_up)

    print('"Keycard" (logic_keyword_local 231)')
    old_k, fan_k = rom_file(old, 'jpn/logic_keyword_local.bin'), rom_file(fan, 'jpn/logic_keyword_local.bin')
    FK = lc.table(fan_k)
    font = logic_font.LogicFont(FK, lambda e: lc.card_rows(FK, e)[5])
    drawn = lc.card_rows(FK, 231, True)[5]
    font.draw_banner(drawn, 'Keycard')

    def gap(rows):
        cols = sorted({x for r in rows for x, v in enumerate(r) if v == logic_font.B_INK})
        g = max(b - a - 1 for a, b in zip(cols, cols[1:]))
        return None if g <= 1 else 'a %d px gap inside the word' % g

    expect('logic_keyword_local 231: "Keycard" with 1 px gaps', gap, lc.card_rows(lc.table(old_k), 231, True)[5], drawn)


def strip_starts(old_id, new_id):
    """The one-line title strips start at cell x 11 (cell coordinates: the grid's own origin counted in)."""
    print('where the one-line title strips start and end, cell x (1.11.6 -> new)')
    for e in (288, 337, 340, 343):
        span = []
        for c in (old_id, new_id):
            g, (x0, _y0) = pl._bundle(c, e).grid(1)
            xs = np.nonzero(g > 0)[1]
            span.append((int(x0 + xs.min()), int(x0 + xs.max())))
        print('  idlocal %d: %d..%d -> %d..%d' % ((e,) + span[0] + span[1]))
        if span[1][0] != 11:
            raise SystemExit('FAILED: the strip of %d starts at x %d, not 11' % (e, span[1][0]))


def find(grid, ink, mask):
    """Is the lettering `mask` (a set of (x, y)) somewhere in the grid: every pixel of it holding `ink` and no pixel
    of the ring round it (so a flat area of the same index is not a match)?"""
    orth, diag = rn.ring_of(mask)
    ring = (orth | diag) - set(mask)
    x0, y0 = min(x for x, y in mask) - 1, min(y for x, y in mask) - 1
    pts = [(y - y0, x - x0, True) for x, y in mask] + [(y - y0, x - x0, False) for x, y in ring]
    on = np.pad(grid == ink, 1)
    h, w = on.shape
    H = max(p[0] for p in pts) + 1
    W = max(p[1] for p in pts) + 1
    if H > h or W > w:
        return False
    acc = np.ones((h - H + 1, w - W + 1), bool)
    for dy, dx, want in pts:
        acc &= on[dy:dy + h - H + 1, dx:dx + w - W + 1] == want
    return bool(acc.any())


def expect(name, check, old, new):
    """check(x) -> None or a reason. It has to give a reason on the 1.11.6 entry and none on the new one."""
    a, b = check(old), check(new)
    if a is None:
        raise SystemExit('FAILED: %s passes on the 1.11.6 entry' % name)
    if b is not None:
        raise SystemExit('FAILED: %s on the new entry: %s' % (name, b))
    print('  %-52s 1.11.6 FAILS (%s); new passes' % (name, a))


def inside(shape, boxes):
    m = np.zeros(shape, bool)
    for x0, x1, y0, y1 in boxes:
        m[y0:y1 + 1, x0:x1 + 1] = True
    return m


def main(fan_path, old_path, dumpdir='dump'):
    fan, old = open(fan_path, 'rb').read(), open(old_path, 'rb').read()
    fan_id, old_id = rom_file(fan, 'jpn/idlocal.bin'), rom_file(old, 'jpn/idlocal.bin')
    fanc, oldc = Idlocal(fan_id), Idlocal(old_id)
    faces = pl.build_faces(fanc)
    big, strip, wedge = pl._names_faces(faces, fan_id, pl._pc(oldc, 337)[2])

    # 282 is redrawn by the gourd class from the fan's entry, the rest by the names class from 1.11.6's
    g_id = rebuild(old_id, {e: fanc.blob(e) for e in (282, 285)}, lz=(282, 285))
    gourd, _i = pl.patch_idlocal(g_id, fan_id, ('gourd',))
    names, info = pl.patch_idlocal(old_id, fan_id, ('names',))
    repl = {e: Idlocal(gourd).blob(e) if e == 282 else Idlocal(names).blob(e) for e in NEW_ENTRIES}
    newc = Idlocal(rebuild(old_id, repl, lz=NEW_ENTRIES))

    def grid(c, e, k):
        return pl._bundle(c, e).grid(k)[0]

    own = rn.Face(4)
    rn.harvest(own, grid(oldc, 282, 0), (28, 130, 18, 33), 7, "President's Plane", '282')

    print('words')
    for e, k, ink, was, box, words, fname in LABELS:
        a = grid(oldc, e, k)
        old_mask = rn.ink_mask(a, ink, box)
        if fname is None:                                   # only the second word of the old label is kept
            runs = rn.segment(old_mask, box)
            want = [set().union(*[r[4] for r in runs[5:]])]
        else:
            if fname == 'strip4':
                strip.space = 4
            elif fname == 'strip':
                strip.space = 4
            face = {'big': big, 'strip': strip, 'strip4': strip, 'wedge': wedge, 'own282': own}[fname]
            want = [rn.layout(face, t, 0, 20)[0] for t in words]

        def check(g, was_mask=old_mask, want=want, ink=ink, was=was, words=words):
            if find(g, ink, was_mask):
                return '"%s" is still there' % was
            for w, t in zip(want, words):
                if not find(g, ink, w):
                    return '"%s" is missing' % t
            return None

        expect('idlocal %d cell %d: %s -> %s' % (e, k, was, ' / '.join(words)), check, a, grid(newc, e, k))
        if words == ['Committee', 'Chamber']:
            g = grid(newc, e, k)
            mids = []
            for w in want:
                x0 = min(x for x, y in w)
                cols = [x for x in range(30, 110) if find(g[:, x - 1:x + rn.text_width(face, words[len(mids)]) + 2],
                                                          ink, w)]
                mids.append(cols[0] + (max(x for x, y in w) - x0) / 2.0)
            print('  centres of "Committee" and "Chamber": %.1f and %.1f' % tuple(mids))
            if abs(mids[0] - mids[1]) > 1:
                raise SystemExit('FAILED: "Chamber" is not centred under "Committee"')

    print('pixels changed against 1.11.6, inside / outside the label boxes')
    for (e, k), boxes in sorted(BOXES.items()):
        a, b = grid(oldc, e, k), grid(newc, e, k)
        diff = a != b
        m = inside(a.shape, boxes)
        n_in, n_out = int((diff & m).sum()), int((diff & ~m).sum())
        print('  idlocal %d cell %d: inside %d, outside %d, boxes %s' % (e, k, n_in, n_out, boxes))
        if n_out:
            raise SystemExit('FAILED: entry %d cell %d changes pixels outside its boxes' % (e, k))
    for e in NEW_ENTRIES:
        for k in (0, 1):
            if (e, k) not in BOXES:
                try:
                    a, b = grid(oldc, e, k), grid(newc, e, k)
                except (IndexError, KeyError):
                    continue
                if (a != b).any():
                    raise SystemExit('FAILED: entry %d cell %d changed and has no box' % (e, k))

    print('stored / decoded size, 1.11.6 -> new (fan stored)')
    new_id = rebuild(old_id, repl, lz=NEW_ENTRIES, pack={328: lz11.compress_exact})      # as patch_idlocal stores it
    ext = {}
    for n, c in (('old', old_id), ('new', new_id), ('fan', fan_id)):
        ext[n] = bufcheck._extents(bufcheck._table(c), len(c))
    for e in NEW_ENTRIES:
        size = lambda n: ext[n][e][1] - ext[n][e][0]
        print('  idlocal %d: %d/%d -> %d/%d (fan %d)' % (e, size('old'), len(oldc.blob(e)), size('new'), len(newc.blob(e)), size('fan')))
    bufcheck.check_plans(new_id, fan_id)
    bufcheck.check_bigg(new_id, fan_id, rom_file(old, 'jpn/upcut_local.bin'), rom_file(fan, 'jpn/upcut_local.bin'),
                        rom_file(old, 'jpn/cutobj_local.bin'), rom_file(fan, 'jpn/cutobj_local.bin'))
    print('  bufcheck checks p and k accept the new idlocal')

    print('"Tower" left in the plaza pictures (tools/bigg_detect.py)')
    templates, _notes = bd.build_templates(fan)
    for e in (337, 340, 343):
        for k in (0, 1):
            def check(g):
                hits = bd.find_labels(g, templates)
                return None if not hits else '%d hit(s), %s' % (len(hits), ', '.join(sorted(set(h['layout'] or 'grand' for h in hits))))

            # on 343 the strip says "Film Lot": no "Tower" there in either build
            a, b = grid(oldc, e, k), grid(newc, e, k)
            if (e, k) == (343, 1):
                if check(a) or check(b):
                    raise SystemExit('FAILED: unexpected hit on the 343 strip')
                continue
            expect('idlocal %d cell %d: no "Tower"' % (e, k), check, a, b)

    print('Costume Trunk sprite (cutobj_local 16)')
    old_co = rom_file(old, 'jpn/cutobj_local.bin')
    new_co = pl.patch_box16(old_co)
    face = pl._map_face_names()

    def bundle(co):
        return pl.Bundle(*(lambda b, o: (b[o[0]:o[1]], b[o[2]:]))(Idlocal(co).blob(16),
                                                                   __import__('struct').unpack_from('<3I', Idlocal(co).blob(16), 0)))

    Ba, Bb = bundle(old_co), bundle(new_co)
    a, (bx, by) = Ba.grid(116)
    b = Bb.grid(116)[0]
    was = rn.ink_mask(a[40 - by:88 - by, -72 - bx:-24 - bx], 10, (0, 47, 9, 20))

    def check(g):
        r = g[40 - by:88 - by, -72 - bx:-24 - bx]
        if find(r, 10, was):
            return '"Costume" is still there'
        for t in ('Clothes', 'Box'):
            if not find(r, 10, rn.layout(face, t, 0, 20)[0]):
                return '"%s" is missing' % t
        return None

    expect('cutobj_local 16: Costume Trunk -> Clothes Box', check, a, b)
    box = [(-72 + 0 - bx, -72 + 47 - bx, 40 + 9 - by, 40 + 31 - by)]
    cells = n_in = n_out = 0
    for k in range(len(Ba.cells)):
        ga, gb = Ba.grid(k)[0], Bb.grid(k)[0]
        diff = ga != gb
        if not diff.any():
            continue
        cells += 1
        kx, ky = Ba.grid(k)[1]
        m = inside(ga.shape, [(-72 - kx, -25 - kx, 49 - ky, 71 - ky)])
        n_in += int((diff & m).sum())
        n_out += int((diff & ~m).sum())
    print('  %d cells differ: inside %d, outside %d (box x -72..-25, y 49..71, sprite coordinates)' % (cells, n_in, n_out))
    if n_out:
        raise SystemExit('FAILED: the sprite changed outside the box label')
    for n, co in (('1.11.6', old_co), ('new', new_co), ('fan', rom_file(fan, 'jpn/cutobj_local.bin'))):
        x = bufcheck._extents(bufcheck._table(co), len(co))[16]
        print('  %-6s stored %d, decoded %d' % (n, x[1] - x[0], len(Idlocal(co).blob(16))))
    bufcheck.check_markers(new_co, rom_file(fan, 'jpn/cutobj_local.bin'))

    plate_and_orphanage(fan, old, dumpdir)
    strip_starts(oldc, newc)
    audit_findings(fan, old, dumpdir)

    print('T marker (cutobj_local 10)')
    fan_co = rom_file(fan, 'jpn/cutobj_local.bin')
    pre = rn.patch_cutobj(fan_co)[0]                      # what the marker step receives for entry 10
    marked = ml.patch_cutobj(pre, dumpdir)[0]
    atlas, parts = ml.load_capcom(dumpdir, ml.NAMES[10])

    def state(co):
        blobs = bb_blobs(co)
        E = ml.Entry(blobs[10], parts)
        _n, pal = ml.gv.palette_of(blobs, 10, 'after')
        return E, ml.analyse(E, pal, atlas, ml.EXTRA_CIRCLES[10])

    def bb_blobs(co):
        c = Idlocal(co)
        out = []
        for i in range(c.n):
            try:
                out.append(c.blob(i) if c.ents[i][0] else b'')
            except Exception:
                out.append(b'')
        return out

    Eo, po = state(old_co)
    En, pn = state(marked)
    Ep, pp = state(pre)
    t = po[0]

    def check(E):
        x0, x1, y0, y1 = t['box']
        sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        if (E.idx[sl] == Ep.idx[sl]).all():
            return 'marker 0 still carries the fan letter'
        return None

    expect('cutobj_local 10 marker 0: M -> T', check, Eo, En)
    changed = np.zeros(En.idx.shape, bool)
    changed[:] = Eo.idx != En.idx
    x0, x1, y0, y1 = t['box']
    m = inside(changed.shape, [(x0, x1, y0, y1)])
    print('  tile sheet: inside the circle %d, outside %d' % (int((changed & m).sum()), int((changed & ~m).sum())))
    if (changed & ~m).any():
        raise SystemExit('FAILED: entry 10 changed outside the T circle')
    for n, co in (('1.11.6', old_co), ('new', marked), ('fan', fan_co)):
        x = bufcheck._extents(bufcheck._table(co), len(co))[10]
        print('  %-6s stored %d, decoded %d' % (n, x[1] - x[0], len(Idlocal(co).blob(10))))
    print('OK')


if __name__ == '__main__':
    main(*sys.argv[1:4])
