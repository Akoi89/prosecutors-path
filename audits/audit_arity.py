# Audit: are there MORE mis-classified control codes like E1E2?
#  A) Corruption signature: any code whose declared arguments contain fullwidth
#     Latin in our ROM - i.e. an argument that got converted to text.
#  B) Suspicion signature: any code we declare arity 0 for, which in the FAN ROM
#     is almost always followed by the SAME constant value. That is exactly how
#     E1E2 (always followed by 68 = 'D') hid from the letter heuristic.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import collections

from dstext import ARGS

# SCOPE - what this does NOT look at:
#   * Only codes present in dump/ctrl_args.json.
#   * Part A finds arguments turned into TEXT (fullwidth Latin, or the wide space
#     U+3000). A wrong-but-still-numeric argument looks fine to it.
#   * Part B only flags a zero-arity code always followed by the same constant.
#     A code whose declared arity is too LARGE is not detected here - E1BE is a
#     standing known false positive for exactly that reason.

CTRL = lambda v: 0xE000 <= v <= 0xF8FF
FW = lambda v: 0xFF01 <= v <= 0xFF5E or v == 0x3000

# (entry, string, code) -> why it is not a fault
ACCEPTED = {
    (397, 14, 0xE1BE): 'E1BE takes no argument; our declared arity is too large, so the text after it '
                       'is read as one',
    (398, 1, 0xE1BE): 'the same E1BE arity error',
}


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)

    # ---- A: corrupted arguments in our ROM -----------------------------------
    hits, accepted, n = [], 0, 0
    for i, strs in sorted(s.ours.items()):
        for j, u in enumerate(strs):
            n += 1
            for _, v, args in A.commands(u):
                if args and any(FW(x) for x in args):
                    if (i, j, v) in ACCEPTED:
                        accepted += 1
                    else:
                        hits.append((i, j, v))
    A.compared('strings', n, A.FAN_STRINGS)
    print('=== A. arguments corrupted into text (the E1E2 signature) ===')
    print('accepted (standing, listed by entry and string): %d' % accepted)
    print('not accepted: %d' % len(hits))
    for i, j, v in hits:
        print('BAD entry %d str %d: code %04X has text in its argument' % (i, j, v))

    # ---- B: zero-arity codes that look like they take a constant argument ----
    follow = collections.defaultdict(collections.Counter)
    for strs in s.fan.values():
        for u in strs:
            for k, v in enumerate(u):
                if CTRL(v) and k + 1 < len(u):
                    follow[v][u[k + 1]] += 1
    print()
    print('=== B. codes we treat as arity 0 but that always carry the same value ===')
    sus = []
    for v, cnt in follow.items():
        if ARGS.get(v, 0) != 0:
            continue
        tot = sum(cnt.values())
        if tot < 8:
            continue
        val, m = cnt.most_common(1)[0]
        if m / tot >= 0.98 and not FW(val) and val < 0x3000:
            sus.append((v, tot, val, m / tot))
    if not sus:
        print('   none - no zero-arity code is followed by a constant')
    for v, tot, val, r in sorted(sus, key=lambda t: -t[1]):
        print('BAD code %04X occurs %d times, followed by %d in %.0f%% of them' % (v, tot, val, r * 100))
    return 1 if hits or sus else 0


A.guard(main)
