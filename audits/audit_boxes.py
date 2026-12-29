# -*- coding: utf-8 -*-
"""Does any string have FEWER message boxes than the fan ROM's?

This is the v1.4.2 defect class and it had no standing audit. `audit_empty.py`
looks for strings empty of TEXT; it computes box counts but only to print them,
never to decide anything. The distinction matters: v1.4.2 hung because seven rows
lost their box-end, and a box that opens with nothing in it never closes.

Found by building a fixture that stripped box-ends and watching audit_empty give
byte-identical output on the broken ROM. An audit that has never failed has not
been tested.

Also BAD: a box with no text that the fan's string does not have, a box of more than three rows
(a card with more rows than the fan's tallest card of its bank), a box of one to three characters
the fan's string does not have, and speaker plates that are not the fan's, one for one.

SCOPE - what this does NOT look at:
  * Only jpn/spt.bin, string by string against the fan. A missing or short entry stops the run.
  * "Fewer boxes than the fan's" is per string: a box lost from a string that has boxes to
    spare is not seen. More boxes is normal (Capcom's prose is longer).
  * Two rows or two boxes that changed places are not seen (codes and counts are equal),
    nor is the wrong name painted on a plate picture.
  * The three-row limit is not applied to the card banks in NOT_MESSAGE_BOX; a card is only
    held to the fan's tallest card of that bank, not to what its own field can show.
  * The accepted rows in ACCEPTED_SPEAKERS and ACCEPTED_SHORT were read once; a change in
    either side's plates, or in the count of short boxes, is reported again.
  * A box cut to four characters or more is not seen here (measure_linewidth.py counts lines).

    python audits/audit_boxes.py [rom.nds [fan spt.bin or fan.nds]]
"""
import os as _os
import sys as _sys
import hashlib

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

from dstext import ARGS, e106_clears                          # noqa: E402

BOXEND = {0xE102, 0xE104, 0xE106, 0xE185, 0xE081}
MAX_ROWS = 3                  # the message box holds three rows
# banks drawn on the description and Logic cards, which have their own size (measure_linewidth.py)
NOT_MESSAGE_BOX = {395, 432}
BLANK = (0x0A, 0x20, 0x3000, 0xFF3F, 0)
SHORT = 3                     # characters; a box this small is usually a box that was cut

# (entry, string) whose speaker plates differ from the fan's: (digest of both lists, why)
ACCEPTED_SPEAKERS = {
    (6, 29): ('9be7ac6706e1',
        'the same plates in the same order; one repeat of a plate fewer'),
    (7, 25): ('4c8e63189d09',
        'plate argument FFFF 14 for 17 20 on one box, as in the Japanese original'),
    (30, 17): ('c2f06bea7eb7',
        'the same plates in the same order; one repeat of the empty plate fewer'),
    (94, 2): ('1efacff167f3',
        'the same plates in the same order; one repeat more'),
    (193, 0): ('704727e94675',
        'the same plates in the same order; one repeat more'),
    (197, 1): ('21e9c98b2a1c',
        'the same plates in the same order; a repeat moved'),
    (213, 3): ('4670303630e3',
        'the same plates in the same order; one repeat more'),
    (267, 22): ('7ee13d8b2624',
        "follows Capcom's rewritten lines (one extra plate change)"),
    (308, 37): ('4c5ac0d0f205',
        'the same plates in the same order; one repeat fewer'),
    (313, 10): ('e15c01015d9c',
        "follows Capcom's rewritten lines (one plate change fewer)"),
    (330, 1): ('7458a3aee354',
        "the clear before the badge notice is absent from Capcom's text; E1CE clears the plate already (second review, 2026-12-24)"),
}

# (entry, string): (short boxes ours, fan). Each is a short exclamation of Capcom's: "Oh!", "Oh?", "No.", "No!", "NO!"
ACCEPTED_SHORT = {
    (77, 0): (1, 0),
    (100, 12): (1, 0),
    (109, 4): (1, 0),
    (151, 12): (1, 0),
    (151, 14): (1, 0),
    (191, 7): (1, 0),
    (291, 18): (1, 0),
    (308, 23): (1, 0),
    (329, 0): (2, 0),
}

def boxes(u):
    """Count box-ends, stepping over control-code arguments so an argument that
    happens to equal a box-end value is not counted as one."""
    return sum(1 for _, v, _a in A.commands(u) if v in BOXEND)


def segments(u):
    """[(ending code or None, units without codes)] - the text of each box as drawn. An {E106}
    only ends a box when a popup follows it or a fade does before any more text."""
    out, cur, k, n = [], [], 0, len(u)
    while k < n:
        v = u[k]
        if not 0xE000 <= v <= 0xF8FF:
            cur.append(v)
            k += 1
            continue
        nxt = k + 1 + ARGS.get(v, 0)
        end = v in (0xE102, 0xE104, 0xE185)
        if v == 0xE106:
            end = e106_clears(u, k)
            m = nxt
            while not end and m < n and 0xE000 <= u[m] <= 0xF8FF:
                end = u[m] == 0xE10D
                m += 1 + ARGS.get(u[m], 0)
        if end:
            out.append((v, cur))
            cur = []
        k = nxt
    out.append((None, cur))
    return out


def empty_boxes(u):
    return sum(1 for end, c in segments(u)
               if end in (0xE102, 0xE104) and all(x in BLANK for x in c))


def tall_boxes(u):
    """Boxes with more rows of text than the message box holds."""
    n = 0
    for _, c in segments(u):
        rows, row = 0, False
        for x in c + [0x0A]:
            if x == 0x0A:
                rows, row = rows + row, False
            elif x not in BLANK:
                row = True
        n += rows > MAX_ROWS
    return n


def speakers(u):
    """The argument of every {E101}, repeats included."""
    return [a for _, v, a in A.commands(u) if v == 0xE101]


def plates_digest(ours, fan):
    return hashlib.sha1(repr((ours, fan)).encode('ascii')).hexdigest()[:12]


def short_boxes(u):
    """Boxes holding one to SHORT characters."""
    return sum(1 for _, c in segments(u) if 0 < sum(x not in BLANK for x in c) <= SHORT)


def card_rows(u):
    """The rows of the tallest box."""
    top = 0
    for _, c in segments(u):
        rows, row = 0, False
        for x in c + [0x0A]:
            if x == 0x0A:
                rows, row = rows + row, False
            elif x not in BLANK:
                row = True
        top = max(top, rows)
    return top


def main():
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None,
               _sys.argv[2] if len(_sys.argv) > 2 else None)
    n = gained = accepted = short_ok = bad = 0
    seen, seen_short = set(), set()
    card_max = {i: max(map(card_rows, s.fan[i])) for i in NOT_MESSAGE_BOX}
    for i, strs in sorted(s.ours.items()):
        for j, u in enumerate(strs):
            f = s.fan[i][j]
            n += 1
            bo, bf = boxes(u), boxes(f)
            gained += bo > bf
            why = []
            if bo < bf:
                why.append('fewer message boxes than the fan (%d, fan %d)' % (bo, bf))
            if empty_boxes(u) > empty_boxes(f):
                why.append('a message box with no text that the fan does not have')
            if i not in NOT_MESSAGE_BOX and tall_boxes(u) > tall_boxes(f):
                why.append('a box of more than %d rows' % MAX_ROWS)
            if i in NOT_MESSAGE_BOX and card_rows(u) > card_max[i]:
                why.append('a card of %d rows, the fan\'s tallest of this bank has %d' % (card_rows(u), card_max[i]))
            if i not in NOT_MESSAGE_BOX:
                pair = (short_boxes(u), short_boxes(f))
                if ACCEPTED_SHORT.get((i, j)) == pair:
                    short_ok += 1
                    seen_short.add((i, j))
                elif pair[0] > pair[1] or (i, j) in ACCEPTED_SHORT:
                    why.append('boxes of %d characters or fewer: %d, the fan has %d' % ((SHORT,) + pair))
            a, b = speakers(u), speakers(f)
            if (i, j) in ACCEPTED_SPEAKERS:
                seen.add((i, j))
                if a != b and ACCEPTED_SPEAKERS[(i, j)][0] == plates_digest(a, b):
                    accepted += 1
                else:
                    why.append('speaker plates are not the accepted ones (or equal the fan\'s again)')
            elif a != b:
                why.append('speaker plates differ from the fan\'s')
            for w in why:
                bad += 1
                print('BAD entry %d str %d: %s' % (i, j, w))
    for i, j in sorted((set(ACCEPTED_SPEAKERS) - seen) | {k for k in ACCEPTED_SHORT
                                                          if k not in seen_short and k[1] >= len(s.ours.get(k[0], ()))}):
        bad += 1
        print('BAD entry %d str %d: listed row is not in the script' % (i, j))
    A.compared('strings', n, A.FAN_STRINGS)
    print('strings with MORE boxes than the fan (normal, longer prose): %d' % gained)
    print('accepted speaker differences: %d of %d listed' % (accepted, len(ACCEPTED_SPEAKERS)))
    print('accepted short boxes: %d of %d listed rows' % (short_ok, len(ACCEPTED_SHORT)))
    print('problems: %d' % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    A.guard(main)
