# Does every string keep what the fan ROM stores AFTER its declared length?
#
# Found by a player on 1.8.2 (Reddit, 2026-09-15): in Episode 3, talking to Ms. Bound
# at the Zodiac Art Gallery fountain opened Larry's scene instead. DS[178] string 23 is
# nothing but {E12E} 3,0x857,1 with a declared length of 4 units; the command's fourth
# argument, 0x18 (string 24, her talk), sits in the slot where a terminator normally
# goes. The injector rebuilt the entry with a plain 0 there, so the jump went to
# string 0. Every other audit gave byte-identical output on the broken and fixed ROMs:
# they all read strings up to their declared length and never look past it.
#
# Compares each built string's terminator slot against the fan ROM's wherever the
# string's content is unchanged from the fan's. A slot the fan fills and we zero is
# LOST; that is the defect.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import spt                                                    # noqa: E402

# SCOPE - what this does NOT look at:
#   * Only strings whose content is identical to the fan's. Where our text differs,
#     the fan's slot belonged to the fan's last command and cannot be carried over
#     blindly; those are counted, not compared (DS[395] str 26 is one: a stray
#     newline after the text, which the engine does not read).
#   * It says nothing about what the unit in the slot MEANS - only that we kept it.

FAN_FILLED = 11               # floor: fan strings with something after their declared length


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    fan = A.container(s.fan_blob)
    filled = kept = changed = 0
    lost = []
    for i in sorted(s.ours):
        ft, ot = spt.tails(fan[i], True), spt.tails(s.entries[i], True)
        for k, t in enumerate(ft):
            if not any(t):
                continue
            filled += 1
            if s.ours[i][k] != s.fan[i][k]:
                changed += 1
            elif list(ot[k]) == list(t):
                kept += 1
            else:
                lost.append((i, k, t, ot[k]))
    A.compared('fan strings with something after their declared length', filled, FAN_FILLED)
    print('  unchanged in our build and kept: %d' % kept)
    print('  our text differs, so not compared: %d' % changed)
    print('LOST - unchanged string, fan slot zeroed or altered: %d' % len(lost))
    for i, k, t, got in lost:
        print('BAD entry %d str %d: fan %s  ours %s' % (i, k, ' '.join('%04X' % u for u in t),
                                                      ' '.join('%04X' % u for u in got)))
    return 1 if lost else 0


A.guard(main)
