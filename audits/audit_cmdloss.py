# Is a DS engine command dropped, added or altered? Every string's commands and arguments are
# compared with the fan's. A difference passes only when accepted_cmdloss.py lists that string
# with the same fingerprint. The loss table (how often each code the fan has is gone from ours)
# is information: a code the official script never has, ratio near 1.0, is DS-only content, the
# class that hung Episode 1.
#
#     python audits/audit_cmdloss.py [built.nds [fan spt.bin or fan.nds]]
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import collections
import difflib
import hashlib

from inject import INDEX_ARGS, DS_VALUE_ARGS                  # noqa: E402
from accepted_cmdloss import ACCEPTED, LAYOUT, LETTER_CODES, NOTES, REASONS      # noqa: E402

# SCOPE - what this does NOT look at:
#   * Command codes and their arguments, string by string against the fan. Not compared that way:
#     the nine codes in IGNORED (layout and pacing, which follow the official wording; box ends,
#     speakers and centring have their own audits) and the argument positions audit_indexargs.py
#     owns (it checks those against the fan). Of the ignored codes, this audit still holds
#     {E107} and {E108} to the largest values in LIMITS (their values are otherwise not looked
#     at) and the count of {E104} and {E20D} per string to the fan's, or to LAYOUT's.
#   * Whether an accepted difference is harmless in play. Each row in accepted_cmdloss.py
#     is one that was read, with the reason; its fingerprint covers both sides, so a new change
#     in an accepted row is reported again. The reason letters have to cover the codes added or
#     taken out; that the wording of a reason is true is not something a program can check.
#   * Rows or boxes that changed places while carrying the same commands.
#   * The loss table below is information only.

IGNORED = {0xE050, 0xE081, 0xE101, 0xE102, 0xE104, 0xE106, 0xE107, 0xE108, 0xE20D}
OWNED = dict(INDEX_ARGS)
OWNED.update(DS_VALUE_ARGS)
OWNED[0xE17F] = (0, 1)
# text speed and pause length; the fan script's own largest are 16 and 360
LIMITS = {0xE107: 10, 0xE108: 360}
LAYOUT_CODES = (0xE104, 0xE20D)


def fingerprint(u):
    return [(v, tuple(x for p, x in enumerate(a) if p not in OWNED.get(v, ())))
            for _, v, a in A.commands(u) if v not in IGNORED]


def changed(ours, fan):
    """The commands taken out, put in or moved, as a set of codes."""
    sm = difflib.SequenceMatcher(None, fan, ours, False)
    return {c for op, x, y, z, w in sm.get_opcodes() if op != 'equal' for c, _ in fan[x:y] + ours[z:w]}


def delta(ours, fan):
    a, b = collections.Counter(c for c, _ in ours), collections.Counter(c for c, _ in fan)
    out = ['+%04X' % c for c in sorted(a - b)] + ['-%04X' % c for c in sorted(b - a)]
    return ' '.join(out) or 'order or arguments of ' + ' '.join('%04X' % c for c in sorted(changed(ours, fan)))


def digest(ours, fan):
    return hashlib.sha1(repr((ours, fan)).encode('ascii')).hexdigest()[:12]


def uncovered(key, why, ours, fan):
    """What the row's reason letters leave unexplained, or explain without it being there."""
    a, b = collections.Counter(ours), collections.Counter(fan)
    codes = {c for c, _ in list((a - b).elements()) + list((b - a).elements())}
    named = set(NOTES[key][0]) if 'N' in why and key in NOTES else set()
    allowed = set(named)
    out = []
    for letter in why:
        allowed.update(LETTER_CODES.get(letter, ()))
        if letter in 'PCF' and not codes & set(LETTER_CODES[letter]):
            out.append('letter %s covers nothing in the row' % letter)
        if letter not in LETTER_CODES:
            out.append('unknown reason letter %s' % letter)
    if codes - allowed:
        out.append('reason %s does not cover %s' % (why, ' '.join('%04X' % c for c in sorted(codes - allowed))))
    if named - codes:
        out.append('the note names %s, which is not added or taken out'
                   % ' '.join('%04X' % c for c in sorted(named - codes)))
    return out


def layout(u, f):
    """(E104 ours, fan, E20D ours, fan)."""
    a = collections.Counter(v for _, v, _a in A.commands(u))
    b = collections.Counter(v for _, v, _a in A.commands(f))
    return tuple(x for c in LAYOUT_CODES for x in (a[c], b[c]))


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    n = accepted = 0
    hits, other = [], []
    seen, seen_layout = set(), set()
    fan_total, lost = collections.Counter(), collections.Counter()
    for i, strs in sorted(s.ours.items()):
        for j, u in enumerate(strs):
            f = s.fan[i][j]
            n += 1
            a, b = fingerprint(u), fingerprint(f)
            for _, v, args in A.commands(u):
                if v in LIMITS and args and args[0] > LIMITS[v]:
                    other.append((i, j, '{%04X %d} is above %d' % (v, args[0], LIMITS[v])))
            t = layout(u, f)
            if t[0] != t[1] or t[2] != t[3]:
                if LAYOUT.get((i, j)) == t:
                    seen_layout.add((i, j))
                else:
                    other.append((i, j, '{E104} %d (fan %d), {E20D} %d (fan %d), not as listed' % t))
            x, y = collections.Counter(c for c, _ in a), collections.Counter(c for c, _ in b)
            fan_total.update(y)
            lost.update(y - x)
            if a == b:
                continue
            if ACCEPTED.get((i, j), (None,))[0] == digest(a, b):
                accepted += 1
                seen.add((i, j))
                other += [(i, j, w) for w in uncovered((i, j), ACCEPTED[(i, j)][1], a, b)]
            else:
                hits.append((i, j, delta(a, b)))
    A.compared('strings', n, A.FAN_STRINGS)
    print('%-6s %9s %9s %7s  (information)' % ('code', 'in fan', 'lost', 'ratio'))
    for ratio, k in sorted(((lost[k] / fan_total[k], k) for k in lost if fan_total[k] >= 10), reverse=True)[:12]:
        print('%-6s %9d %9d %7.2f' % ('%04X' % k, fan_total[k], lost[k], ratio))
    print('strings whose commands differ from the fan and are accepted: %d of %d listed'
          % (accepted, len(ACCEPTED)))
    for k, why in sorted(REASONS.items()):
        print('  %s: %s' % (k, why))
    print('not accepted: %d' % len(hits))
    for i, j, d in hits:
        print('BAD entry %d str %d: commands differ from the fan (%s)' % (i, j, d))
    named = {(i, j) for i, j, _ in hits}
    other += [(i, j, 'listed in ACCEPTED, but its commands equal the fan\'s')
              for i, j in sorted(set(ACCEPTED) - seen - named)]
    other += [(i, j, 'listed in LAYOUT, but the counts equal the fan\'s')
              for i, j in sorted(set(LAYOUT) - seen_layout - {(i, j) for i, j, _ in other})]
    for i, j, why in other:
        print('BAD entry %d str %d: %s' % (i, j, why))
    return 1 if hits or other else 0


if __name__ == '__main__':
    A.guard(main)
