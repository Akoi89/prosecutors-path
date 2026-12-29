# -*- coding: utf-8 -*-
"""Typographic anomalies in the dialogue, compared against an older build or the fan's script.

    python audits/audit_typography.py [NEW.nds] [OLD.nds | fan spt.bin | fan.nds]
    python audits/audit_typography.py --selftest

Every other check in here measures WIDTH. None of them can see a spurious space,
an empty bracket, or a line that opens with a comma, because none of those make a
line too wide. That is exactly how v1.9.0's development build came to put a space
after 144 re-opened brackets ("( but maybe" instead of "(but maybe") and survive a
full review: the text was the wrong shape, not the wrong size.

It is COMPARATIVE on purpose. Several of these quirks exist in the fan patch and
in every release we have made, so an absolute count means nothing; what matters is
whether a class got WORSE than the build you are comparing to. Exit code is 1 only
if something did. Without a second argument the fan's script is the baseline:
no class of the clean build is worse than the fan's.

SCOPE - what this does NOT look at:
  * Only dialogue strings (those with a speaker), and only the classes listed in FIXTURES.
  * A class that stays level while the faults move to other rows is not seen.
  * Rows or boxes that changed places.

--selftest feeds it eight deliberately broken strings and checks it catches each,
the same discipline as audits/audit_fixtures.py. An instrument that reports zero is
worthless until you have watched it report something.
"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import collections
import json
import struct

from spt import all_strings                                   # noqa: E402
import rowfold                                                # noqa: E402
from dstext import RESET, e106_clears                         # noqa: E402

CTRL = lambda v: 0xE000 <= v <= 0xF8FF
SPEAKER = 0xE101
SPACE, PAREN_OPEN, PAREN_CLOSE = 0xFF3F, 0xFF08, 0xFF09
# fullwidth . , ! ? ; : and the closing bracket
TIGHT = {0xFF0E, 0xFF0C, 0xFF01, 0xFF1F, 0xFF1B, 0xFF1A, 0xFF09}
ARGS = {int(k, 16): v for k, v in
        json.load(open(_os.path.join(A.REPO, 'dump', 'ctrl_args.json'))).items()}


def boxes(u):
    """[[line, line, ...], ...] of visible units, control codes and their args gone."""
    out, box, line, i, n = [], [], [], 0, len(u)
    while i < n:
        v = u[i]
        if CTRL(v):
            i += 1
            for _ in range(ARGS.get(v, 0)):
                if i < n and not CTRL(u[i]):
                    i += 1
            # {E106} is in dstext.RESET but only ends a box when a prompt/popup
            # code follows it before the next visible text unit (dstext.e106_clears,
            # DELTA 7b) - its handler (overlay 7 0x020ACEB0) otherwise only does
            # the engine's read-mark bookkeeping and returns, so the engine keeps
            # writing into the box already on screen. Treating every {E106} as a
            # box end made this audit report 16 phantom "line starts with a space"
            # hits on 2026-09-21, where the space is a perfectly ordinary one
            # between two words that genuinely share a line. {E185} and {E081} are
            # string-final in every occurrence. RESET itself is left alone because
            # other callers use it to mean "codes that can end a message".
            if v in RESET and (v != 0xE106 or e106_clears(u, i)):
                box.append(line); out.append(box); box, line = [], []
            continue
        if v == 0x0A:
            box.append(line); line = []; i += 1; continue
        if v == 0:
            i += 1; continue
        line.append(v); i += 1
    box.append(line); out.append(box)
    return [b for b in out if any(b)]


# Never allowed, whatever the baseline holds: a break inside a word that a colour code splits.
MARK_CUT = 'mark cut from its coloured word'
QUOTE_CUT = 'quote cut from its coloured word'
NEVER = (MARK_CUT, QUOTE_CUT)
# . , ! ? ; : ) , both apostrophe forms, closing quote and the ellipsis
CLOSING = TIGHT | {0x2019, 0x201D, 0x201C, 0x2025}


def colour_cuts(u):
    found, seen, i = set(), [0, 0], 0
    while i < len(u):
        v = u[i]
        if v == 0x0A and i + 1 < len(u):
            nxt = u[i + 1]
            after = u[i + 2] if i + 2 < len(u) else 0
            word = 0xFF21 <= after <= 0xFF3A or 0xFF41 <= after <= 0xFF5A
            opens = nxt == 0x201C and word                # the same unit opens and closes
            if seen[1] in (0xE040, 0xE042) and nxt in CLOSING and not opens:
                found.add(MARK_CUT)
            if seen[1] in (0xE041, 0xE043) and seen[0] == 0x201C:
                found.add(QUOTE_CUT)
        seen = [seen[1], v]
        i += 1 + (ARGS.get(v, 0) if CTRL(v) else 0)
    return found


def anomalies(u):
    """Set of anomaly names present in one string."""
    found = colour_cuts(u)
    for box in boxes(u):
        for li, line in enumerate(box):
            if not line:
                if 0 < li < len(box) - 1 and box[li - 1] and box[li + 1]:
                    found.add('empty line between two full ones')
                continue
            if line[0] == SPACE:
                found.add('line starts with a space')
            if line[-1] == SPACE:
                found.add('line ends with a space')
            if line[0] in TIGHT:
                found.add('line starts with punctuation')
            for j in range(len(line) - 1):
                a, b = line[j], line[j + 1]
                if a == SPACE and b == SPACE:
                    found.add('double space')
                if a == SPACE and b in TIGHT:
                    found.add('space before punctuation')
                if a == PAREN_OPEN and b == SPACE:
                    found.add('space after an open bracket')
                if a == PAREN_OPEN and b == PAREN_CLOSE:
                    found.add('empty brackets')
    return found


def scan(blob):
    """(counts, sites, dialogue strings read) of one spt.bin."""
    n = struct.unpack_from('<I', blob, 0)[0] // 8
    read = 0
    c = collections.Counter()
    where = collections.defaultdict(list)
    for i in range(n):
        o, sz = struct.unpack_from('<II', blob, i * 8)
        if not sz or blob[o:o + 4] != b' TPS':
            continue
        for si, _a, _l, u in all_strings(blob[o:o + sz], ds=True):
            if SPEAKER not in u:
                continue
            read += 1
            for k in anomalies(u):
                c[k] += 1
                if len(where[k]) < 5:
                    where[k].append((i, si))
    return c, where, read


def _fw(s):
    return [SPACE if ch == ' ' else ord(ch) - 0x21 + 0xFF01 for ch in s]


FIXTURES = [
    ('space after an open bracket',       [PAREN_OPEN, SPACE] + _fw('but maybe')),
    ('double space',                      _fw('a') + [SPACE, SPACE] + _fw('b')),
    ('space before punctuation',          _fw('yes') + [SPACE, 0xFF01]),
    ('line starts with a space',          [SPACE] + _fw('hello')),
    ('line ends with a space',            _fw('hello') + [SPACE]),
    ('line starts with punctuation',      [0xFF0C] + _fw('then')),
    ('empty brackets',                    [PAREN_OPEN, PAREN_CLOSE]),
    ('empty line between two full ones',  _fw('a') + [0x0A, 0x0A] + _fw('b')),
    (MARK_CUT,                            [0xE041] + _fw('word') + [0xE040, 0x0A, 0xFF0E]),
    (QUOTE_CUT,                           [0x201C, 0xE041, 0x0A] + _fw('word')),
]


def selftest():
    bad = 0
    for name, units in FIXTURES:
        got = anomalies(units + [0xE102])
        ok = name in got
        print('  %-38s %s' % (name, 'DETECTED' if ok else '*** MISSED ***'))
        bad += not ok
    clean = anomalies(_fw('Just a normal line of dialogue.') + [0xE102])
    print('  %-38s %s' % ('clean control flags nothing', 'ok' if not clean else '*** %s ***' % clean))
    bad += bool(clean)
    print()
    print('selftest: %d of %d fixtures detected' % (len(FIXTURES) - bad + 0, len(FIXTURES)))
    return 1 if bad else 0


FAN_DIALOGUE = 3700           # floor: strings with a speaker


def main():
    argv = _sys.argv[1:]
    if '--selftest' in argv:
        return selftest()
    new = A.load(argv[0] if argv else None)
    old = argv[1] if len(argv) > 1 else None
    if old is not None and old.lower().endswith('.nds'):
        base = rowfold.fold_spt(A.file_of(A.read(old), 'jpn/spt.bin', old), old)
    else:
        base = A.fan_blob(old)
    if base == new.blob:
        A.cannot('the baseline is the same script as the build, so nothing is compared')
    cn, wn, read = scan(new.blob)
    co, _wo, read_old = scan(base)
    A.compared('dialogue strings', min(read, read_old), FAN_DIALOGUE)
    print('%-38s %10s %10s %9s' % ('anomaly', 'baseline', 'this build', 'change'))
    print('-' * 70)
    worse = []
    for k in sorted(set(co) | set(cn)):
        a, b = co[k], cn[k]
        d = b - a
        print('%-38s %10d %10d %+9d%s'
              % (k, a, b, d, '  WORSE' if d > 0 else ('  better' if d < 0 else '')))
        if d > 0 or (b and k in NEVER):
            worse.append(k)
    print()
    if not worse:
        print('no anomaly class got worse')
        return 0
    print('REGRESSIONS:')
    for k in worse:
        for ei, si in wn[k]:
            print('BAD entry %d str %d: %s (the class got worse or is never allowed; one of its sites)' % (ei, si, k))
    return 1


if __name__ == '__main__':
    A.guard(main)
