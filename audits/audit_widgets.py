# Audit 3: the option-widget banks (confrontation / Logic Chess lines, Logic
# keywords). 453/454/455 (Mind Chess) must be one line each, no wider than the
# real SMALL-font field the 2026-09-27 text-box sweep proved (SMALL_BANKS
# below) - not a fan-relative comparison. 456/457 are drawn in the message box
# (inject.py SMALL_WIDGET_BANKS comment), so their limit is its 240 px. The
# description/Logic banks keep the older rule: no wider than the widest line the
# fan translation ever put in that same widget, in the MAIN dialogue font.
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import spt                                                    # noqa: E402
import dstext                                                 # noqa: E402
import fontwidths                                             # noqa: E402

# SCOPE - what this does NOT look at:
#   * ONLY the option-widget banks (453-457). Every other bank's line widths are
#     unchecked here; the dialogue box is checked at build time instead.
#   * 453/454/455 (Mind Chess option/question/banner rows) are measured in the
#     SMALL face they actually draw in, against the fixed field widths the
#     2026-09-27 text-box sweep proved (SMALL_BANKS below) - NOT the widest
#     line the fan itself drew, which is a MAIN-font measurement and means
#     nothing for a SMALL-font widget (a capture of the option bar showed a
#     row drawn clipped where a MAIN measurement said it still fit).
#     456/457 are held to the 240 px of the message box; the description and
#     Logic banks keep the older fan-relative MAIN comparison, their field
#     widths have not been measured.
#   * Rows exchanged within 453/454 are not seen: each still fits its field.
#   * Measures rendered width only - says nothing about whether the text is right.

CTRL = lambda v: 0xE000 <= v <= 0xF8FF
BOXEND = {0xE102, 0xE104, 0xE106, 0xE185, 0xE081}

def lines_of(u):
    """widths of each display line, and the line count.

    Every one of these rows ends on a box-end code (usually {E106}, used here
    as a terminator, never actually flushing a box mid-widget), which this
    walk also treats as a line end - so a plain trailing 0.0 for "the empty
    line after the last real one" always showed up here, and `len(w) > 1`
    below could never be False. Fixed 2026-09-27: drop trailing empty lines
    (but always keep at least one, so an empty row still reports [0.0]).
    """
    out, cur = [], 0.0
    for v in u:
        if v == 0x0A or v in BOXEND:
            out.append(cur); cur = 0.0
        elif not CTRL(v) and v >= 0x20:
            cur += dstext._w(chr(v))
    out.append(cur)
    while len(out) > 1 and out[-1] == 0.0:
        out.pop()
    return out


def small_lines_of(u, small_adv):
    """Same shape as lines_of(), measured with the SMALL1 table (the face
    banks 453-455 actually draw) instead of dstext._w's MAIN table. Of the
    fan's two redrawn accent slots, SMALL1 has no U+0415 record at all, and
    its U+30A7 record (6px) is unverified as the actual redrawn glyph rather
    than a coincidentally valid entry - so both map to a plain fullwidth 'e'
    here, the same fallback inject.py's widget path and names.py's
    WIDGET_BANKS use."""
    out, cur = [], 0.0
    for v in u:
        if v == 0x0A or v in BOXEND:
            out.append(cur); cur = 0.0
        elif not CTRL(v) and v >= 0x20:
            vv = 0xFF45 if v in (0x0415, 0x30A7) else v
            a = small_adv.get(vv) if small_adv else None
            if a is None and 0x20 <= vv <= 0x7E:
                a = small_adv.get(vv - 0x21 + 0xFF01) if small_adv else None
            cur += 9999 if a is None else a
    out.append(cur)
    while len(out) > 1 and out[-1] == 0.0:
        out.pop()
    return out

# Fixed field widths the 2026-09-27 text-box sweep proved for the Mind Chess
# SMALL-font banks (a capture of the option bar placed 453's field at 189; a
# capture of the question bar plus the fan's own shipped rows placed 454's at
# 229; 455 is a single-line banner whose field is the same 189 as 453's option
# bar). Never derived from a row in the bank itself, so a fan placeholder
# ("Temp." dev text, 453/54) cannot inflate the limit the way the old
# fan-widest-row budget could.
SMALL_BANKS = {453: 189, 454: 229, 455: 189}

DIALOGUE_BANKS = {456: 240, 457: 240}     # drawn in the message box, MAIN font
BANKS = [453, 454, 455, 456, 457, 395, 391, 432, 438]
FAN_ROWS = 2851               # floor: rows of these banks in the fan script


def main():
    fan_rom = A.fan_rom(_sys.argv[2] if len(_sys.argv) > 2 else None)
    s = A.load(_sys.argv[1] if len(_sys.argv) > 1 else None, _sys.argv[2] if len(_sys.argv) > 2 else None)
    # Measure in the SAME units the build gates rows in: on the estimate model this audit
    # disagreed with a ROM wrapped in real pixels about which rows were over.
    adv, px = fontwidths.widths(fan_rom)
    if not dstext.use_real_widths(adv, px):
        A.cannot('cannot read the dialogue font advances from %s' % fan_rom)
    small_adv = fontwidths.small_widths(fan_rom)
    if not small_adv:
        A.cannot('cannot read the SMALL font advances; 453/454/455 cannot be measured')

    total = 0
    hits = []
    print('%-6s %8s %8s %8s %8s' % ('entry', 'rows', 'fanmax', 'ourmax', 'over'))
    for i in BANKS:
        if i not in s.ours:
            A.cannot('the fan script has no bank %d' % i)
        limit = SMALL_BANKS.get(i)
        measure = (lambda u: small_lines_of(u, small_adv)) if limit is not None else lines_of
        fanmax = max(max(measure(u)) for u in s.fan[i])
        if i in DIALOGUE_BANKS:
            limit = DIALOGUE_BANKS[i]
        ourmax, over = 0.0, 0
        for j, u in enumerate(s.ours[i]):
            total += 1
            w, fw = measure(u), measure(s.fan[i][j])
            ourmax = max(ourmax, max(w))
            # A row the fan itself drew that wide is the fan's own (453 holds a few untranslated
            # rows and a developer placeholder over the field); only a row this build widened counts.
            bound = limit if limit is not None else fanmax
            if max(w) > bound + 0.5 and max(w) > max(fw) + 0.5:
                over += 1
                hits.append((i, j, '%.0f px, the limit is %.0f (fan row %.0f)' % (max(w), bound, max(fw))))
            if i in (453, 454, 455) and len(w) > 1 and len(fw) == 1:
                hits.append((i, j, 'lost its single line (%d lines)' % len(w)))
        print('%-6d %8d %8.0f %8.0f %8d' % (i, len(s.ours[i]), fanmax, ourmax, over))
    A.compared('rows of the widget banks', total, FAN_ROWS)
    print('problems: %d' % len(hits))
    for i, j, why in hits:
        print('BAD entry %d str %d: %s' % (i, j, why))
    return 1 if hits else 0


A.guard(main)
