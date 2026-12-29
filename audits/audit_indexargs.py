# -*- coding: utf-8 -*-
"""Does every string-index argument (other than {E187}/{E081}) still point at
the fan's string?

Several engine commands carry arguments that are STRING INDICES within the
same spt entry: a rebuttal's statement pointers ({E11F}/{E120}), a choice
menu's target ({E187}, covered by audit_choicearg.py instead), and several
narrower codes ({E080}, {E0B0}, {E1C1}, {E164}, {E161}, {E162}, {E1A6},
{E1E9}, {E11B}, {E160}), and since 2026-09-27 the six string-selecting codes
VERIFY2 found outside the table: {E200} (Mind Chess option: bank-453 row and
target string), {E1FD}/{E20A} (question: bank-454 row and target string),
{E17E}/{E17F}/{E180} (talk topic / presented item / default response: target
string). Those six were identical to the fan in every build measured (1.9.1,
1.10.0, merged next), so they are a guard, not a fix; the fixture in
audit_fixtures.py (break_indexarg_e200) proves this audit sees them. Both value
spaces are DS-specific and neither is remapped anywhere in the toolchain -
tools/dstext.py appends the Collection's own argument units unchanged, so any
re-cut (region_align / RECUT_SHIFTED) that skews an entry's string layout
skews these arguments with it. DS entry 92 (Case 2, Gavelle's rebuttal) proved
the effect: its {E11F}x5/{E120} statement pointers were every one -1 against
the fan, statement 0 pointed at an empty stub, no statement box was drawn, and
the ARM9 data-aborted (rig, 2026-09-22; CRASH_ENTRY92_20260922.md). DS entry
248 (Case 4) carries the identical fault. tools/inject.py's
`_restore_index_args` (the table is `INDEX_ARGS`, imported from there so this
audit and the fix can never drift apart) copies the listed argument positions
of each of these codes from the fan, per string; this audit checks the built
ROM actually carries the fan's values.

Also checked here, same method: `DS_VALUE_ARGS` ({E131}, entry 411/map0c) - not
a string index into this entry, but still a DS-specific value (a map/area id
list) the Collection must not override; before the fix one occurrence differed
from the fan across the whole game (compared/differ 431/1, measured on the pre-fix
build); a fixed build reads 431/0.

Also checked: {E187} (strip id and target string), {E081} (its target string,
after rowfold has mapped the split rows' own jumps back), the item id of
{E17F} (position 0) and the page of {E254}.

Method, for every code in CODES, per string: the string's COUNT of the code must
equal the fan's, and the listed argument positions of each occurrence, ours vs
fan, in order, must be equal. A string that differs either way is BAD unless it
is in ACCEPTED.

    python audits\\audit_indexargs.py

SCOPE - what this does NOT look at:
  * Arguments that are not listed: {E100}, {E12F} and the other animation,
    sound and position arguments (audit_cmdloss.py compares those).
  * Two occurrences, or two rows, that changed places with equal arguments.
    Two whole rows exchanged in banks 453/454 are not seen.
  * An occurrence whose listed positions run past its argument list (a string
    cut at its declared length) is BAD, not skipped.
  * It compares ours against the fan; it does not check that the fan's own
    value is in range (the fan ROM runs on the DS engine already).
  * Pictures: an answer picture that is drawn wrong is not seen.
"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

from dstext import ARGS                                       # noqa: E402
from inject import INDEX_ARGS, DS_VALUE_ARGS                  # noqa: E402

CODES = dict(INDEX_ARGS)
CODES.update(DS_VALUE_ARGS)
CODES[0xE081] = (0,)
CODES[0xE17F] = (0, 1)        # the item presented, and the string it leads to

FAN_OCCURRENCES = 12517       # floor: how many of CODES the fan script carries

# (entry, string, code) -> (our argument tuples, the fan's, why it differs on purpose)
ACCEPTED = {
    (330, 0, 0xE142): ([(257, 136, 0, 45)], [], 'Capcom\'s camera pan to where the camera already is'),
}


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    compared = dict.fromkeys(CODES, 0)
    total = accepted = 0
    hits, seen = [], set()
    for i, strs in sorted(s.ours.items()):
        for j, u in enumerate(strs):
            ours, fan = A.commands(u), A.commands(s.fan[i][j])
            for code, positions in CODES.items():
                a = [args for _, v, args in ours if v == code]
                b = [args for _, v, args in fan if v == code]
                if not a and not b:
                    continue
                total += len(b)
                why = None
                if len(a) != len(b):
                    why = '%d times, the fan has %d' % (len(a), len(b))
                else:
                    for k, (x, y) in enumerate(zip(a, b)):
                        compared[code] += 1
                        vo = [x[p] for p in positions if p < len(x)]
                        vf = [y[p] for p in positions if p < len(y)]
                        if len(vo) != len(positions) or vo != vf:
                            why = '#%d ours %s fan %s' % (k, vo, vf)
                            break
                if why is None:
                    continue
                if ACCEPTED.get((i, j, code), (None, None))[:2] == (a, b):
                    accepted += 1
                    seen.add((i, j, code))
                else:
                    hits.append((i, j, code, why))
    for i, j, code in sorted(set(ACCEPTED) - seen - {h[:3] for h in hits}):
        hits.append((i, j, code, 'listed in ACCEPTED, but no longer differs'))
    for code in CODES:
        print('{%04X} occurrences compared: %d' % (code, compared[code]))
    A.compared('fan occurrences of the listed codes', total, FAN_OCCURRENCES)
    print('accepted: %d' % accepted)
    print('BAD - string-index and value arguments that differ from the fan: %d' % len(hits))
    for i, j, code, why in hits:
        print('BAD entry %d str %d: {%04X} %s' % (i, j, code, why))
    return 1 if hits else 0


A.guard(main)
