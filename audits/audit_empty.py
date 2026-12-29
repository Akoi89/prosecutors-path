# Find strings that are EMPTY (no printable text) in our ROM but had text in the
# fan ROM. An empty message can open a box with nothing in it and never advance -
# the failure the user just hit in Episode 1.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

from dstext import ARGS                                       # noqa: E402

# SCOPE - what this does NOT look at, so nobody has to guess:
#   * "Empty" means no PRINTABLE characters in a string where the fan has some. A string that
#     keeps even one letter passes. Box-ends are audit_boxes.py's job.
#   * Nothing outside jpn/spt.bin: no graphics, no localisation tables.


def printable(u):
    """count of visible characters, walking control-code arguments correctly"""
    n = i = 0
    while i < len(u):
        v = u[i]
        if 0xE000 <= v <= 0xF8FF:
            i += 1 + ARGS.get(v, 0)
            continue
        if 0xFF01 <= v <= 0xFF5E or 0x21 <= v <= 0x7E or v == 0xFF3F:
            n += 1
        i += 1
    return n


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    n, hits = 0, []
    for i, strs in sorted(s.ours.items()):
        for j, u in enumerate(strs):
            n += 1
            pf = printable(s.fan[i][j])
            if pf and not printable(u):
                hits.append((i, j, pf))
    A.compared('strings', n, A.FAN_STRINGS)
    print('strings EMPTY in ours but non-empty in fan: %d' % len(hits))
    for i, j, pf in hits:
        print('BAD entry %d str %d: no text, the fan has %d characters' % (i, j, pf))
    return 1 if hits else 0


A.guard(main)
