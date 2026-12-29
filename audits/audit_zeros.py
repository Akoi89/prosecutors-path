# -*- coding: utf-8 -*-
"""Does the built ROM ever ship a 0x0000 unit in TEXT position - the DS script
interpreter's own end-of-string marker - anywhere the fan didn't already ship
one there?

The DS engine walks a string with its own arity table (arm9 0x0200DD10-DDFA):
a control code's own argument units are skipped over, but the first plain
0x0000 unit it meets ends the string right there, and everything after it
never runs. tools/inject.py's `_has_zero_in_text` guard (added in DELTA 5,
section 4 of the DSONLY investigation) checks a converted string for exactly
this BEFORE it is accepted, and keeps the fan's version if it finds one - but
that guard only runs on the main per-string conversion path. The DELTA 5
refuter found two paths that ship Capcom text without ever calling it:

  * the row-by-row sparse-bank path (tools/inject.py, the `conv[j2] = flat`
    assignment reached when a bank is rebuilt row by row rather than whole),
    which supplied 247 rows in entries 453/454;
  * the two localization-table patches, entries 432 (dump/jpn_trial/detailMsg.bin)
    and 395 (dump/jpn/logicKW.bin), patched in AFTER the main conversion loop.

Both were measured by hand at 0 zeros on the day of the fix. This audit makes
that permanent by checking the WHOLE built ROM's spt.bin directly, regardless
of which code path put a string there - it does not care how a string was
produced, only what is in it.

Method: for every ' TPS' entry present in the built ROM, for every string
(spt.all_strings, string 0 included), walk its units arity-aware (ARGS, so a
control code's own argument units - which may legitimately be 0 - are never
mistaken for the terminator) and record every literal 0x0000 unit that sits
BEFORE the string's declared length (the "declared end"; units the entry
keeps past that point are a tail/terminator slot, not text - see
tools/spt.py's `tails` docstring, and are out of scope here on purpose). A
flagged zero is ALLOWED only when the fan's string at the same (entry, string)
also has a text-position zero, walked the same way, whose immediately
preceding units are identical to ours - so a stray literal zero the fan
itself ships (entry 95 str 16, a {00} right after {E121} at the seam DELTA
2's seam-cue restoration copies verbatim from the fan) is accepted, and
nothing else is.

Also BAD: a string with more of a 0xFFFF, kana or kanji unit than the fan's string has, which
is Japanese or a stray terminator left in text (U+30A7 is exempt: the fan font draws e-grave
there).

    python audits\\audit_zeros.py

SCOPE - what this does NOT look at:
  * "Immediately preceding units match" compares the last 4 units before the
    zero (fewer if the zero is closer than that to the string's start),
    clipped at each string's own start; it is a heuristic that identifies
    "the fan's own stray zero, copied forward," not a formal proof of
    provenance. A coincidental 4-unit match elsewhere would be misjudged; none
    is known to exist.
  * A missing entry, a parse failure or a different string count stops the run (exit 1,
    the entry named).
  * This does not simulate the ARM9 interpreter or re-derive the DS arity
    table; it trusts dstext.ARGS, the same table tools/inject.py's own guard
    uses, so a code missing from that table would be misread here exactly as
    it would be by the guard it is checking.
  * It does not distinguish which code path produced a string - it reads the
    finished spt.bin, so it covers the main conversion path, the row-by-row
    path and the localization-table patches alike, and would catch a zero
    from a path nobody has written yet.
"""
import collections
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import spt                                                    # noqa: E402
from dstext import ARGS                                       # noqa: E402

MATCH_WINDOW = 4  # units of preceding context that must match to allow a zero
ACCENT_SLOT = 0x30A7


def foreign(u):
    """Count of each 0xFFFF, kana and kanji unit in text position."""
    return collections.Counter(v for v in text_units(u) if v != ACCENT_SLOT
                               and (v == 0xFFFF or 0x3040 <= v <= 0x30FF or 0x4E00 <= v <= 0x9FFF))


def text_units(u):
    i, n = 0, len(u)
    while i < n:
        if 0xE000 <= u[i] <= 0xF8FF:
            i += 1 + ARGS.get(u[i], 0)
        else:
            yield u[i]
            i += 1


def zero_positions(u, length):
    """Indices of every literal 0x0000 unit in TEXT position (never a control
    code's own argument, walked arity-aware exactly like the inject.py guard
    this checks) before `length`, the string's declared end."""
    out = []
    i, n = 0, len(u)
    while i < n:
        v = u[i]
        if 0xE000 <= v <= 0xF8FF:
            i += 1 + ARGS.get(v, 0)
        else:
            if v == 0 and i < length:
                out.append(i)
            i += 1
    return out


def preceding(u, k):
    return u[max(0, k - MATCH_WINDOW):k]


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    fan = A.container(s.fan_blob)
    walked = found = allowed = 0
    hits, strays = [], []
    for i in sorted(s.ours):
        fan_strs = {j: (length, u) for j, _, length, u in spt.all_strings(fan[i], True)}
        for j, _, length, u in spt.all_strings(s.entries[i], True):
            walked += 1
            extra = foreign(u) - foreign(fan_strs.get(j, (0, ()))[1])
            if extra:
                strays.append((i, j, sorted(extra.items())))
            zeros = zero_positions(u, length)
            if not zeros:
                continue
            fan_length, fan_u = fan_strs.get(j, (0, ()))
            fan_zeros = zero_positions(fan_u, fan_length) if fan_u else []
            for k in zeros:
                found += 1
                win = preceding(u, k)
                if any(preceding(fan_u, fk) == win for fk in fan_zeros):
                    allowed += 1
                else:
                    hits.append((i, j, k, win))
    A.compared('strings', walked, A.FAN_STRINGS)
    print('zero-in-text-position units found: %d' % found)
    print('zeros allowed as the fan\'s own: %d' % allowed)
    print('BAD - zeros not accounted for by the fan: %d' % len(hits))
    for i, j, k, win in hits:
        # ascii(): the preceding units can hold Japanese, which a cp1252 console cannot print
        print('BAD entry %d str %d: unit %d is 0000, preceding %s' % (i, j, k, ascii(spt.render(win))))
    print('BAD - strings with more 0xFFFF, kana or kanji than the fan\'s: %d' % len(strays))
    for i, j, extra in strays:
        print('BAD entry %d str %d: %s more than the fan has'
              % (i, j, ', '.join('U+%04X x%d' % x for x in extra)))
    return 1 if hits or strays else 0


A.guard(main)
