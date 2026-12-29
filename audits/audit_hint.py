# Is every SPT buffer-size hint big enough for the strings actually stored?
#
# Prompted by claude-2f's DSP-ADPCM finding: 17 audio clips declared a sample
# count far below what their data held, and an earlier audit passed them because
# it checked each index entry against its file and both agreed on a number that
# was simply too small. Consistency is not correctness.
#
# The same shape exists here. Each ' TPS' header carries a u16 at 0x08 that the
# engine uses as a buffer-size hint. It is NOT derived from the records, so a
# build that copies it from the source while writing LONGER strings would leave a
# hint that is internally consistent with nothing and too small for the data.
# Capcom's English is routinely longer than the Japanese it replaces, so this is
# exactly the direction that would bite.
#
# Checks the hint against the ACTUAL longest string in each entry, not against
# any other stored copy of the value.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import collections
import struct

# SCOPE - what this does NOT look at:
#   * Only the 0x08 buffer hint. Other header fields are unchecked.
#   * A margin of +0 is normal, not tight - the fan ROM ships 394 entries at
#     exactly hint == longest.


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None, fold=False)
    fan = A.container(s.fan_blob)
    short, worse, checked = [], [], 0
    margin = collections.Counter()
    for i in sorted(s.ours):
        a, b = s.entries[i], fan[i]
        ah, bh = struct.unpack_from('<H', a, 0x08)[0], struct.unpack_from('<H', b, 0x08)[0]
        al = max(map(len, s.ours[i]))
        bl = max(map(len, s.fan[i]))
        checked += 1
        if ah < al:
            short.append((i, ah, al, bh))
        else:
            margin[min(ah - al, 999)] += 1
        # did we SHRINK a hint relative to the fan's while making its strings longer?
        if ah < bh and al > bl:
            worse.append((i, bh, ah, bl, al))
    A.compared('entries', checked, A.FAN_ENTRIES)
    print('hints SMALLER than the longest string they must hold: %d' % len(short))
    for i, h, l, fh in short:
        print('BAD entry %d: hint %d, longest string %d (fan hint %d)' % (i, h, l, fh))
    print('smallest margins: %s' % sorted(margin)[:6])
    print('entries where the hint shrank while the text grew: %d' % len(worse))
    for i, bh, ah, bl, al in worse:
        print('BAD entry %d: hint %d -> %d while longest %d -> %d' % (i, bh, ah, bl, al))
    return 1 if short or worse else 0


A.guard(main)
