# Audit 1: independently re-read every title strip by template-matching the
# harvested glyphs, and compare to the FAN_TITLES readings plates.py relies on.
# A misread strip = a card that now carries the wrong official name.
#
# Exit 1: a reading that disagrees and is not on the accepted list below, an official name Capcom's
# tables do not hold, or a guard that no longer matches. Exit 2: the input cannot be read.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import hashlib                                                # noqa: E402
import json                                                   # noqa: E402

import plates as P                                            # noqa: E402
from nitro import ncgr                                        # noqa: E402

# SCOPE - what this does NOT look at:
#   * Only the evidence/profile title strips and nameplates in jpn/idlocal.bin.
#     No other graphic in the game is checked by anything.
#   * Reads the FAN artwork and compares against the expected tables; it cannot
#     tell whether our redrawn output is correct, only whether the source we keyed
#     off matches. The redrawn result has no automated check at all.
#   * Glyph matching cannot split the hand-squeezed long titles; those 12 were
#     confirmed by eye once and are taken on trust since (ACCEPTED_READINGS).
#   * Capcom's tables are matched by the title's words, not by which strip: two
#     official titles given to each other's strips are not seen.

# Optional input override, so a deliberately broken fixture can be audited
# without touching dump/. Accepts an idlocal.bin, or a .nds from which
# jpn/idlocal.bin is pulled. NOTE: a BUILT ROM carries the REDRAWN strips, so
# pointing this at out/ reports every retitled card as a disagreement; that is
# the redraw, not a misread. See audits\audit_fixtures.py.
def _idlocal_bytes(arg):
    if arg is None:
        return A.read(_os.path.join(A.REPO, 'dump', 'ds_fan', 'jpn', 'idlocal.bin'))
    d = A.read(arg)
    return A.file_of(d, 'jpn/idlocal.bin', arg) if arg.lower().endswith('.nds') else d


# strip -> what the matcher reads on the fan's own strip. All are limits of the matcher (l and I are
# the same glyph, squeezed titles cannot be split), each checked by eye against the fan's picture.
ACCEPTED_READINGS = {
    91: "Kicole's Wpe Pecomer",
    99: '5LllstpmU wtscbs Csss',
    114: 'Prison lnvestigation',
    149: 'lnstant Camera',
    150: "Ldver's Sherbet Saldn",
    153: 'lS-7 lncident File',
    160: 'Liquid Analysis Pesults',
    168: 'Crard ?wer Pampblet',
    186: 'lSV lrcidsrt LdcLmsrts',
    193: 'Cdmmemdratice PhUd',
    196: 'SscLrity camera Phdtd',
    205: 'SS-5 lncident Files',
    206: "Lsosrsr'-sLtsp-ckspsrt",
    209: "Cameron's ?stimony",
    211: 'Mysterious 5loodstain',
    214: 'Lrrrr-prrsrrrr Lkr-- Kror',
    259: 'lsaac Dover',
    260: 'lsaac Dover',
    265: 'lsaac Dover',
}
FAN_STRIPS = 177              # floor: strips plates.py holds a reading for
T = None


def runs_of(g):
    txt = [any(g[y][x] == 1 for y in range(16)) for x in range(128)]
    out, s = [], None
    for x in range(128):
        if txt[x] and s is None: s = x
        if not txt[x] and s is not None: out.append((s, x)); s = None
    if s is not None: out.append((s, 128))
    return out

def cut(g, a, b):
    return [tuple(1 if g[y][x] == 1 else 0 for y in range(16)) for x in range(a, b)]

def match(cols):
    """Best glyph for these columns; returns (char, distance)."""
    best, bd = None, 1e9
    for ch, gc in T.glyphs.items():
        if abs(len(gc) - len(cols)) > 1:
            continue
        w = max(len(gc), len(cols))
        d = 0
        for i in range(w):
            c1 = cols[i] if i < len(cols) else tuple([0]*16)
            c2 = gc[i] if i < len(gc) else tuple([0]*16)
            d += sum(1 for y in range(16) if c1[y] != c2[y])
        d /= float(w)
        if d < bd: best, bd = ch, d
    return best, bd

def read_strip(i):
    g = T._grid(i)
    out, worst = [], 0.0
    prev_end = None
    for (a, b) in runs_of(g):
        if prev_end is not None and a - prev_end >= 4:
            out.append(' ')
        ch, d = match(cut(g, a, b))
        out.append(ch if ch else '?')
        worst = max(worst, d)
        prev_end = b
    return ''.join(out), worst

def main():
    global T
    T = P.Titles(P.Plates(_idlocal_bytes(_sys.argv[1] if len(_sys.argv) > 1 else None)))
    hits = []
    accepted = 0
    print('=== A. re-reading each fan title strip ===')
    for i, expected in sorted(P.FAN_TITLES.items()):
        got, worst = read_strip(i)
        if got.replace(' ', '') == expected.replace(' ', ''):
            continue
        if ACCEPTED_READINGS.get(i) == got:
            accepted += 1
        else:
            hits.append((i, 'expected %r, reads %r (worst distance %.2f)' % (expected, got, worst)))
    A.compared('title strips', len(P.FAN_TITLES), FAN_STRIPS)
    print('accepted readings that differ: %d of %d listed' % (accepted, len(ACCEPTED_READINGS)))

    print()
    print('=== B. every official title must exist in Capcom\'s own tables ===')
    en = json.loads(A.read(_os.path.join(A.REPO, 'dump', 'loc_en.json')).decode('utf-8'))
    known = {t.strip() for rows in en.values() for _, t in rows if t}
    for i, (fan, off) in sorted(P.TITLES.items()):
        # trims (P.Titles.candidates) are built from the official title's own words,
        # so the full official title is what must exist in the Collection tables
        if off not in known:
            hits.append((i, 'official name %r is not in the Collection tables' % off))
    print('official names checked: %d' % len(P.TITLES))

    print()
    print('=== C. the fan text plates.py expects must match the strip it edits ===')
    for i, (fan, off) in sorted(P.TITLES.items()):
        if P.FAN_TITLES.get(i) != fan and i not in P.RETAIL_JAPANESE:
            hits.append((i, 'the guard text of TITLES disagrees with FAN_TITLES'))
    # rows for strips the fan never translated are guarded by the strip's own pixels, not a reading:
    # the fan's strip must still be the retail one the row was written for, byte for byte
    fan_titles = P.Titles(P.Plates(_idlocal_bytes(None)))
    for i, (text, want) in sorted(P.RETAIL_JAPANESE.items()):
        d, o = fan_titles._embedded_off(i)
        have = hashlib.sha256(bytes(ncgr(d[o:])[0])).hexdigest()
        if have != want or i not in P.TITLES or P.TITLES[i][0] != text:
            hits.append((i, 'the retail-Japanese guard disagrees with the fan strip'))
    print('retail-Japanese guard rows: %d' % len(P.RETAIL_JAPANESE))

    print()
    print('problems: %d' % len(hits))
    for i, why in hits:
        print('BAD strip %d: %s' % (i, why))
    return 1 if hits else 0


A.guard(main)
