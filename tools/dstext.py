# -*- coding: utf-8 -*-
"""Convert Collection (official) text units into DS-renderable units.

The engine's control codes take a fixed number of argument units (portrait ids,
speaker ids, timings, 0xFFFF sentinels). Those must pass through untouched -
fullwidth-ing them corrupts the script. Argument counts were derived from the
official corpus as the minimum observed run length after each code
(see dump/ctrl_args.json); min == p01 == p05 for every code, which is what a
fixed arity looks like.

Dialogue becomes fullwidth with U+FF3F as the space - the same choice the AAI2 fan
patch made (its text is 80.8% fullwidth, with 259k uses of U+FF3F).

Lines are wrapped by PIXEL width, not character count: the fan patch installed a
variable-width font, so a fixed cell budget wastes most of the box. There is a hard
trade-off between clipping a line's right edge and spilling to an invisible 4th line;
the budget is set to avoid clipping, which is the uglier failure.

When a message needs more than one box, the lines are spread EVENLY across the boxes
rather than filled greedily. Greedy filling turns a 4-line thought into 3 lines plus a
one-word orphan on a box of its own; balancing gives
2 + 2, which is how the original script reads.
"""
import json, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SPACE = 0xFF3F
# Calibrated from an in-game screenshot: a line measuring 208px in this model was
# clipped at the right edge, and a 201px line fit, so the usable box is ~205px.
# 200 leaves a margin for error in the per-glyph estimates. Do NOT raise this - at
# 224px, 20,120 lines clip mid-word, which is far more destructive than the ~9% of
# messages that spill to a hidden 4th line.
LINE_PX = 200
NARROW = set("iljtfIJ.,!?:;'()[]|")
WIDE = set('mwMW@')
CTRL = lambda v: 0xE000 <= v <= 0xF8FF
# {E104} ends a box too - it auto-advances instead of waiting for input.
#
# {E106} IS NOT A BOX END, and treating it as one is a live defect. Its handler,
# overlay 7 0x020ACEB0, clears interpreter flag bit 14, calls the read-mark
# bookkeeping at 0x020ACBCC and returns 1 so the interpreter carries straight on.
# It never touches the render buffer index, the render context or the canvas. Only
# {E102} (0x020ACE34) and {E104} (0x020ACE70) reach the path that zeroes the buffer
# index, re-inits the render context and wipes the canvas; {E185} and {E081} are
# string-final in every occurrence (61/61 and 2642/2642 in the JP script) so their
# behaviour does not arise. {E100} is what OPENS a box, argument 0, and {E101}
# re-opens one only when the box flag says it is closed, otherwise it just swaps
# the nameplate and continues in place.
#
# Consequence of getting this wrong: the wrapper fitted the text on each side of an
# {E106} into three lines INDEPENDENTLY, while the engine kept writing into the box
# already on screen, so the two ran together, the line went over the box width and
# the renderer chopped it mid-word with nothing on screen to say so. Seen in the
# SHIPPED release at entry 59 string 0 (Episode 2): the script holds a one-line
# question, then {E108 32} {E106} {E101} {E107 3}, then a two-line sentence, and the
# screen showed one box where the second sentence ran straight on from the question
# mark on the same line and was cut off mid-word at the box edge, losing two words.
# Proof: a photograph taken on the rig. The fan's own line at that
# site is a single box too, which is the tell: the fan AUTHORED for this behaviour.
# {E106} STAYS IN THIS SET, and the reason is specific: tools/loc_patch.py:205
# preserves a string's trailing box-end with
#     tail = [v for v in u if CTRL(v) and v in dstext.RESET][-1:]
# so with {E106} out of RESET a string whose last box-end IS an {E106} loses it.
# That is what went wrong on the first attempt, measured: 322 occurrences
# disappeared, ALL of them string-final (322/322 within the last three units) and
# confined to the two loc_patch-handled banks, entry 432 (226) and entry 395 (96),
# and audit_boxes reported 322 strings with fewer boxes than the fan at exit 1.
# TWO THINGS THE FIRST VERSION OF THIS COMMENT GOT WRONG, corrected by a refuter
# pass: no string was reverted to the fan's text by inject's safety net (strings
# byte-identical to the fan number 6,001 in every build, before and after, and
# coverage is 94.6% either way), and the count was 322, not 285. Do not repeat
# either claim.
#
# So RESET keeps {E106} for every OTHER caller, and only convert()'s own
# box-splitting loop treats it differently: DELTA 7b (e106_clears(), defined
# below) narrowed the "never flushes" rule to the {E106}s the Japanese retail
# actually keeps a box open across. Where e106_clears() is False, {E106} is
# buffered like any ordinary control token so it stays at its exact stream
# position while the text on both sides is laid out as ONE box-run and
# paginated with real {E102} breaks - the Fender case this was written for.
# Where it is True (a prompt/popup code follows), {E106} flushes a box exactly
# as every other RESET code does. audits/audit_typography.py and
# audits/measure_linewidth.py import the same e106_clears() so all three agree
# on which {E106} ends a box.
#
# WHAT IT IS WORTH: figures are not repeated here because the instrument that
# measures them (audits/measure_linewidth.py) changed alongside this rule, so
# an old number quoted next to a new one would compare two different rulers.
RESET = {0xE102, 0xE104, 0xE106, 0xE185, 0xE081}
LETTER = lambda v: 0x41 <= v <= 0x5A or 0x61 <= v <= 0x7A
BOX_LINES = 3
# Two kinds of page turn, and using the wrong one is very visible:
#   {E102} ends a box and WAITS for a button press  (830 JP precedents with {E107})
#   {E108}<delay>{E104} ends a box and AUTO-ADVANCES - what cutscene narration uses,
#   e.g. DS[206] str10 chains three pages this way, and the plane scene in DS[52].
# Whichever the surrounding message already uses is the one to emit.
WAIT_BREAK = 0xE102
AUTO_BREAK = 0xE104
AUTO_DELAY = 0x3C          # frames; JP uses 0x5A/0x3C/0x46 most in this position
# {E107}'s argument is TYPEWRITER PACING, not a box opener. Corrected 2026-09-21
# from the binary: the handler stores the argument into ctx+0x1E and the dispatcher
# copies it into the yield timer after every character (0x0200E114 -> 0x0200E13C),
# so it sets how fast the text prints. The older comment here claimed <03> opens a
# fresh box and <02> continues inline, and that reading is what sent a whole
# afternoon after the wrong cause: the Fender line that is chopped mid-word already
# carries <03> in the shipped build. 3 is still the right value to emit after a
# break because it is what the JP script uses there (512x against 70x for <02>) and
# it is what the blue thought box in eng_trial/logic00_11 opens with, so the name
# below is kept - but it is a PACE, and do not reason about box structure from it.
# (The countdown itself was not traced, so "strongly indicated" rather than proven.)
NEW_BOX_ARG = 0x0003

# Rewrite Capcom's {E107} argument from 2 to 3 where it OPENS a box. See the long
# note at the call site in convert(). Set False to build the old behaviour for a
# side-by-side comparison; the counter is how many sites were rewritten.
BOX_OPEN_FIX = False
_STATS = {'boxopen': 0}
# Internal monologue renders blue, and the trigger is the PARENTHESIS, not a control
# code - 93% of thought boxes in both the JP and fan ROMs close their parens inside the
# same box. Splitting "(...)" across a page break leaves the new box without an opening
# paren, and it renders white. So a break inside parens closes and reopens them, which
# is exactly how the original script formats multi-box thoughts.
# A box-terminating code RESETS the engine's inline style register, exactly as it drops the
# blue thought colour when a "(" is stranded. Proved on hardware 2026-09-03: flip one byte so
# a term opens with {E043} instead of {E041} and box 1 turns green while box 2 stays WHITE
# either way - yet a span OPENED inside box 2 still renders. Box 2 can draw style; it just
# cannot inherit it. So a break inside a styled span must close and re-open it, exactly as
# parens are, and it must re-emit the CACHED opener, never a hard-coded {E041}: most of the
# affected spans in the script are {E043}.
# {E041} (orange keyword) and {E043} (green) OPEN a styled span; {E040} and {E042} both
# CLOSE one - e.g. a parenthetical listing two highlighted items in a row, each its own
# open/close pair. Do NOT read {E042} as an opener because it is frequent and often
# follows {E041}: that inference is wrong, and caching it as a style makes the emitter
# re-open a CLOSER after a break. Emit {E040} as the closer (the dominant one, 1276 uses,
# and it pairs with both openers).
STYLE_OFF = 0xE040
STYLE_CLOSERS = (0xE040, 0xE042)
STYLE_ON = (0xE041, 0xE043)
PAREN_OPEN = 0xFF08
PAREN_CLOSE = 0xFF09
# The source's newlines are almost all SOFT wrap for the Collection's own box, which is
# far wider than the DS box - honouring them produces ragged three-line messages
# (a two-word line, a long line, a one-word line). Measured over the
# whole English corpus: 20,516 of 26,172 newlines end a line of 40-59 visible chars,
# capped hard at 59 - the signature of a fixed-width wrapper. Only the 79 newlines
# immediately followed by {E20D} are structural: that code opens a new laid-out row,
# as in {E043}<date row> <newline> {E20D}<place row>{E040} on a location card.
LAYOUT_ROW = 0xE20D
# {E20D} also CENTRES its row, and only its row. The Collection's cards put the whole place
# on one row ("Detention Center - Visitor's Room"); on the DS that row is too wide, the
# wrapper broke it with a bare newline, and the tail ("Room") printed flush left under the
# centred text on 22 of 82 cards in 1.8.2 (seen in the rig, Ep2 ch3; Reddit report). The
# fan ROM gives the building and the room a row each, so a place row splits at its " - "
# into two {E20D} rows when both halves fit and the card stays within one box; a row that
# still has to wrap re-opens {E20D} on the wrapped line so it is centred too.
CARD_SEP = 0xFF0D           # the fullwidth hyphen of " - "
# The DS font has no fullwidth apostrophe/quote (U+FF07 / U+FF02) - they render as a
# stray underline. The fan patch uses the curly forms instead: U+201D as the apostrophe
# (16,482 uses) and U+201C as the double quote - at BOTH ends (925 of its quotations
# open and close on U+201C). The font has no separate closing-quote glyph: U+201D IS
# the apostrophe, so closing with it drew "Gourdy'. for "Gourdy". in every release
# through 1.6.1 (~1,070 sites; found by the 2026-09-03 rig playtest).
APOS = 0x201D
DQ_OPEN = 0x201C
DQ_CLOSE = 0x201C

from paths import data as _data
ARGS = {int(k, 16): v for k, v in json.load(open(_data('ctrl_args.json'))).items()}
DEFAULT_ARGS = 0

# Centring offsets the engine cannot draw. At runtime the engine replaces {E20D} in its laid-out
# buffer with {E050 n}, n = (240 - w) // 2, w = the row's pixel width in the dialogue font.
# Two values of n break, and both are values the engine reads as a control unit:
#  * n = 10 is the unit 0x0A, a newline, so the row is drawn FLUSH LEFT (shown on an emulator,
#    2026-10-10: a title row of 219 px, which makes n = 10, drew at the left edge, rows at
#    n = 9, 11, 12, 13, 14, 32 and 70 centred, and a static {E050 9}, {E050 11} or {E050 13} at
#    the start of a row centred correctly). Such a row gets a static {E050 11} in place of its
#    {E20D}: 11 is within 1 px of true centre for a 219 or 220 px row.
#  * n = 0 (a row 239 or 240 px wide) is the unit 0x0000, which ENDS the text. Shown on the same
#    emulator the same day: a statement box whose first row was a 239 px {E20D} row printed
#    completely empty, even a following {E050 1} row vanished, while rows at n = 1 and n = 2
#    printed fine and centred. A row that fills the line has nothing to centre, so its {E20D} is
#    simply removed: a plain row starts at the left margin, which is where n = 0 would have put
#    it, and plain rows are what the whole game already draws.
# A row wider than 240 px (n < 0) cannot be centred at all; it is a wrapping bug, so the pass
# refuses it instead of guessing.
BAD_CENTRE_OFFSETS = frozenset({0, 10})
CENTRE_OFFSET_CODE = 0xE050
CENTRE_SAFE_OFFSET = 11
CENTRE_LINE_PX = 240        # the n = (240 - w) // 2 of the engine, not the wrap budget
ROW_END_CODES = (0xE102, 0xE104)


def centre_rows(units):
    """[(index of the {E20D}, pixel width of its row, engine offset n)] for a finished unit
    list. A row is the units after the {E20D} up to the next 0x0A, {E102}, {E104} or the end;
    codes are skipped with their ARGS arity and every other unit costs W(). A second {E20D}
    inside an open row is not measured here, see doubled_centres(). Uses whatever width
    model is installed, so the caller must be on the dialogue face with real advances (see fix_centre_offsets)."""
    rows = []
    start, px, k, n = None, 0, 0, len(units)

    def close():
        if start is not None:
            rows.append((start, px, (CENTRE_LINE_PX - px) // 2))

    while k < n:
        v = units[k]
        if v == 0x0A or v in ROW_END_CODES:
            close()
            start, px = None, 0
            k += 1 + (ARGS.get(v, 0) if v != 0x0A else 0)
            continue
        if CTRL(v):
            if v == LAYOUT_ROW and start is None:
                start, px = k, 0
            k += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        if start is not None:
            px += W(chr(v))
        k += 1
    close()
    return rows


def doubled_centres(units):
    """Indexes of every {E20D} that comes after another one in the same row. The engine turns
    each into its own {E050 n}, so the row is moved twice and ends at the right edge."""
    out, seen, k, n = [], False, 0, len(units)
    while k < n:
        v = units[k]
        if v == 0x0A or v in ROW_END_CODES:
            seen = False
        elif v == LAYOUT_ROW:
            if seen:
                out.append(k)
            seen = True
        k += 1 + (ARGS.get(v, DEFAULT_ARGS) if CTRL(v) else 0)
    return out


def unusable_offset(n):
    """True for an engine offset that cannot be drawn: one of BAD_CENTRE_OFFSETS, or negative
    (the row is wider than the line)."""
    return n < 0 or n in BAD_CENTRE_OFFSETS


def static_bad_offsets(units):
    """Indexes of every static {E050 n} with n in BAD_CENTRE_OFFSETS."""
    out, k, n = [], 0, len(units)
    while k < n:
        v = units[k]
        if CTRL(v):
            if v == CENTRE_OFFSET_CODE and k + 1 < n and units[k + 1] in BAD_CENTRE_OFFSETS:
                out.append(k)
            k += 1 + ARGS.get(v, DEFAULT_ARGS)
        else:
            k += 1
    return out


def _closes(u, k, marks):
    """True if u[k] closes the word before it. A quote unit also opens words, so it counts
    only with no letter after it, the apostrophe also as a possessive 's."""
    def letter(j):
        v = u[j] if j < len(u) else 0
        return 0xFF21 <= v <= 0xFF3A or 0xFF41 <= v <= 0xFF5A
    if u[k] not in marks:
        return False
    if u[k] not in (APOS, DQ_CLOSE, 0x2019, 0x201D):
        return True
    return not letter(k + 1) or (u[k] == APOS and u[k + 1] == 0xFF53 and not letter(k + 2))


def _refit(u, start):
    """The line opened at u[start] has just gained a word. If it is now wider than the line
    and is the last of a box with a row to spare, one more space in it becomes a break (in
    place). False if it cannot be made to fit that way."""
    def ends_box(k):
        v = u[k]
        return v in RESET and (v != 0xE106 or e106_clears(u, k + 1 + ARGS.get(v, DEFAULT_ARGS)))
    k, px, spaces = start, 0, []
    while k < len(u) and u[k] != 0x0A and not (CTRL(u[k]) and ends_box(k)):
        v = u[k]
        if CTRL(v):
            k += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        if v == SPACE:
            spaces.append((k, px))
        if v:
            px += W(chr(v))
        k += 1
    if px <= LINE_PX:
        return True
    if k < len(u) and u[k] == 0x0A:
        return False
    rows, j = 1, 0
    while j < k:                        # rows of this box so far
        v = u[j]
        if CTRL(v):
            if ends_box(j):
                rows = 1
            j += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        rows += v == 0x0A
        j += 1
    fits = [s for s, at in spaces if at <= LINE_PX and px - at - W(chr(SPACE)) <= LINE_PX]
    if rows >= BOX_LINES or not fits:
        return False
    # leave two words on the new row where there is a choice
    u[fits[-2] if len(fits) > 1 and fits[-1] == spaces[-1][0] else fits[-1]] = 0x0A
    return True


def keep_marks(units):
    """Post-pass over a finished dialogue row. The tokenizer splits a word at a colour
    code, so the wrapper can end a line between a coloured word and the mark that closes
    it ("security{E040}|."), or between an opening quote and its coloured word. The break
    moves to the space in front of that word; the space stays, unseen, at the end of the
    line above. No unit is added or dropped and no control code but a colour code changes
    place, so saved positions still point where they did. Returns (units, rows moved)."""
    u = list(units)
    marks = {ord(c) for c in u'\uff0e\uff0c\uff01\uff1f\uff1b\uff1a\uff09\u2019\u201d\u2025'}
    marks |= {APOS, DQ_CLOSE, ELLIPSIS_UNIT}
    colour = STYLE_ON + STYLE_CLOSERS
    moved = i = 0
    space = prev = before = None      # last space of the line; the two units before i
    while i < len(u):
        v = u[i]
        if v == 0x0A and space is not None and i + 1 < len(u) and (
                (prev in STYLE_CLOSERS and _closes(u, i + 1, marks)) or
                (prev in STYLE_ON and before == DQ_OPEN)):
            old = list(u)
            u[space + 1:i + 1] = [0x0A] + u[space + 1:i]
            if _refit(u, space + 2):
                moved += 1
            else:
                u = old
            space = prev = before = None
            i += 1
            continue
        if v == SPACE:
            space = i
        elif v == 0x0A or (CTRL(v) and v not in colour):
            space = None
        before, prev = prev, v
        i += 1 + (ARGS.get(v, DEFAULT_ARGS) if CTRL(v) else 0)
    return u, moved


def fix_centre_offsets(units):
    """Post-pass over a finished unit list. A row opened by {E20D} whose engine offset is 10
    gets a static {E050 CENTRE_SAFE_OFFSET} in place of the {E20D}; one whose offset is 0
    loses the {E20D} (see BAD_CENTRE_OFFSETS). Returns (units, count of rows changed).
    n depends on the real width of the row, so this needs the dialogue face with the ROM's
    real advances; on a widget face or the estimate model it RAISES rather than guess which
    rows are affected. Also raises on a row wider than the line (n < 0), and if the result
    would hold a static {E050 0} or {E050 10}, whether the source carried one or this pass
    made one."""
    if WIDTH_FN is not _w or not _REAL:
        raise RuntimeError('centring pass needs the dialogue font\'s real advances '
                           '(dstext.use_real_widths); they are not loaded, so rows at an '
                           'unusable offset ({E050 0} or {E050 10}) cannot be told from the rest')
    change = {}
    for i, px, nn in centre_rows(units):
        if nn < 0:
            raise ValueError('{E20D} row of %d px at unit %d is wider than the %d px line'
                             % (px, i, CENTRE_LINE_PX))
        if nn == 10:
            change[i] = (CENTRE_OFFSET_CODE, CENTRE_SAFE_OFFSET)
        elif nn == 0:
            change[i] = ()
        elif nn in BAD_CENTRE_OFFSETS:
            raise ValueError('no rewrite is defined for engine offset %d (unit %d)' % (nn, i))
    if change:
        fixed = []
        for i, v in enumerate(units):
            if i in change:
                fixed.extend(change[i])
            else:
                fixed.append(v)
        units = fixed
    bad = static_bad_offsets(units)
    if bad:
        raise ValueError('static {E050 %d} at unit %d is read by the engine as a control unit'
                         % (units[bad[0] + 1], bad[0]))
    return units, len(change)


# Which {E106}s the box really stays open across. Measured on the Japanese
# retail script, counting the text lines on both sides of each {E106} together
# inside one box-run: where one of these codes comes after the {E106} and
# before the next visible text, 210 of the 283 cases with text after carry more
# than 3 lines across it, which a 3-line box cannot hold, so the screen clears
# there. Every other {E106} with text after: 0 of 27 go over 3 lines, and the
# rig photographed the box staying open at one of them (entry 59 str 0).
# E113 and E19C are in the set because they sit beside E163/E198/E1CF in the
# over-3 cases; on their own the retail has only 5 cases of them, none over 3.
E106_CLEARS = {0xE163, 0xE1CF, 0xE198, 0xE160, 0xE113, 0xE234, 0xE19C}


def e106_clears(units, k):
    """True if the {E106} whose code+args end at index k is followed, before the
    next visible text unit or a box-ending RESET code other than E106, by a code
    in E106_CLEARS.

    Walks forward from k using each control code's ARGS arity, skipping
    whitespace/newlines/the null separator on the way. Stops - and returns
    False - at the first visible text unit or at a RESET code other than E106
    (a real box end); returns True as soon as a code in E106_CLEARS is met.
    Shared by convert() below and, via import, by audits/audit_typography.py
    and audits/measure_linewidth.py, so all three agree on which {E106} ends a
    box.
    """
    n = len(units)
    while k < n:
        v = units[k]
        if CTRL(v):
            if v in E106_CLEARS:
                return True
            if v in RESET and v != 0xE106:
                return False
            k += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        if v in (0x0A, 0x20, 0x09, 0, 0x3000, SPACE):
            k += 1
            continue
        return False
    return False


# Control codes that exist only in the Collection's script and have a direct DS
# equivalent. The DS engine skips a code it does not know and then reads the
# code's argument units as text; an argument of 0 ends the string early, and the
# closing {E10E} of the pair is left orphaned - the scene stops and the game hangs
# (Ep1 Audience Area, right after Knight's introduction: {E2A0 2,1,0} where the
# fan ROM has {E10D 2,1,0}; 15 such sites in every release through v1.5.0).
# Codes with no DS equivalent (E2B0 = inline button icon) are left in place here
# and the injector keeps the fan's string for that message instead.
OFFICIAL_TO_DS = {0xE2A0: 0xE10D}

# Ellipses print as U+2025, the glyph the fan ROM uses for every one of its own, and not
# as fullwidth periods, which draw the same dot but are LETTERS to the engine: it flaps
# the speaker's mouth while printing them. A silent '............' box (a Logic Chess
# wait, a stunned pause) therefore had Edgeworth talking through it in 1.4.0 through
# 1.8.0 (Reddit report, reproduced in the rig 2026-09-06 from one save state: fullwidth
# periods flap with print-mode argument 7 and 8 alike; U+2025 is still on every printing
# frame, and normal speech keeps animating). Same count of units, same advance, so
# nothing re-wraps and nothing moves. Runs of three or more only; a lone period is a
# period.
ELLIPSIS_UNIT = 0x2025

# The fan patch's own per-glyph advances, read from the player's ROM at build
# time by fontwidths.py. Empty until use_real_widths() is called, and then the
# estimate below is bypassed. A glyph the table does not list gets a full cell,
# so an unmeasured character can only wrap EARLY, never clip.
_REAL = {}

def use_real_widths(widths, line_px):
    """Swap the dialogue width model from the estimate to the font's own metrics.

    Call once, before converting anything. The widgets that wrap with their own
    face (the description card, Logic cards) save and restore LINE_PX and
    WIDTH_FN around their own call, so they are unaffected either way - but that
    save/restore is why this must not happen lazily in the middle of one.
    """
    global _REAL, LINE_PX
    if not widths:
        return False
    _REAL = widths
    LINE_PX = line_px
    return True

def _estimate(ch):
    """The original character-class model.

    Its units are arbitrary and run about 12% compressed against real pixels, so it
    only means anything against a budget cut in the SAME units (LINE_PX 200, and the
    widget budgets in loc_patch.BOXES). Never mix it with a real-pixel budget, or the
    other way round: doing so once cost 2,163 char units of Menus & UI coverage.
    """
    o = ord(ch)
    if o == SPACE: return 5                       # the game's space glyph
    if 0xFF01 <= o <= 0xFF5E:                     # fullwidth Latin -> its ASCII form
        ch = chr(o - 0xFF01 + 0x21); o = ord(ch)
    if o >= 0x2E80: return 12                     # real CJK keeps a full cell
    if o == 0x2025: return 4                      # ellipsis dot, same advance as '.'
    if ch in NARROW: return 4
    if ch in WIDE: return 9
    return 7

def _w(ch):
    if not _REAL:
        return _estimate(ch)
    o = ord(ch)
    a = _REAL.get(o)
    if a is None:
        # The table is keyed by what the engine is actually fed, which is the
        # FULLWIDTH form; it holds no plain ASCII at all. Callers that measure in
        # ASCII (inject's row-budget test, names.py) would otherwise price every
        # letter at a fallback and flatten the model to monospace.
        if 0x21 <= o <= 0x7E:
            a = _REAL.get(o - 0x21 + 0xFF01)
        elif o == 0x20:
            a = _REAL.get(SPACE)
    if a is not None:
        return a
    # Eight printable ASCII have no glyph in this font at all (" ' \ ^ ` { | }).
    # Pricing them at a full cell inflated inject's row budget, which is a max over
    # the fan's own rows, and let 39 extra over-wide rows through. The estimate is
    # much closer than a flat cell, and corpus-wide only one codepoint ever misses.
    return _estimate(ch)

# The width model above is the DIALOGUE box's. Other widgets draw other fonts: the
# evidence/profile description card uses a smaller face whose advances were measured
# in game on 2026-09-02 (see loc_patch.DESC_FONT). Callers that wrap for such a widget
# set WIDTH_FN for the duration of their convert() call; everything below measures
# through W() so the swap is complete.
WIDTH_FN = _w
def W(ch):
    return WIDTH_FN(ch)

# The MAIN dialogue font (arm9 table at 0x45B4C) has no accented codepoints of its
# own, so _fw's decomposition fallback below normally drops the accent and prints a
# plain letter. The fan team redrew two accented letters into unused slots of that
# same font: e-grave is drawn at U+30A7 and e-acute at U+0415 (both width 8). The
# glyph rows are stored least-significant bit first; an early check read them
# mirrored and swapped the two, which showed on screen as an acute where the script
# has a grave (rig capture, 2026-09-27). Only these two - no other accented letter
# has a slot here, and
# c-cedilla in particular has no glyph anywhere, so it stays a plain c through the
# fallback below. The evidence/profile description card and the Logic card use a
# SMALLER face (loc_patch.desc_font) whose slots have not been checked for accents,
# so their callers turn this switch off for the duration of their convert() call,
# the same way they swap WIDTH_FN/LINE_PX.
ACCENT_SLOTS_ON = True
ACCENT_SLOTS = {0x00E8: 0x30A7, 0x00E9: 0x0415}

def _fw(ch):
    o = ord(ch)
    if o == 0x20: return chr(SPACE)
    if 0x21 <= o <= 0x7E: return chr(o - 0x21 + 0xFF01)
    if (0xFF01 <= o <= 0xFF60 or 0x3000 <= o <= 0x30FF
            or 0x4E00 <= o <= 0x9FFF or 0x2010 <= o <= 0x203B): return ch
    if ACCENT_SLOTS_ON and o in ACCENT_SLOTS:
        return chr(ACCENT_SLOTS[o])
    d = unicodedata.normalize('NFD', ch)
    base = ''.join(c for c in d if not unicodedata.combining(c))
    if base and base != ch: return ''.join(_fw(c) for c in base)
    return ch

def _chunk(val):
    """Break one token that is wider than a whole line into line-sized pieces.

    Only ever called on a token that cannot fit however it is placed, so there is
    no good break point to look for; fill each line and cut. A single unit wider
    than LINE_PX still goes out whole, because a glyph cannot be split.
    """
    out, cur, px = [], [], 0
    for u in val:
        uw = W(chr(u))
        if cur and px + uw > LINE_PX:
            out.append(cur); cur, px = [], 0
        cur.append(u); px += uw
    if cur:
        out.append(cur)
    return out

def _layout_full(tokens, cells0=0):
    """Assign each token a line number, wrapping at LINE_PX. Control tokens have no
    width but must keep their position. Returns (tokens_with_lines, line_count).

    cells0 is width already spent on the first line before any token here: a box
    break inside a parenthesised thought re-opens the paren, and that glyph is
    emitted by the caller, so without this the first line is budgeted short by
    its width and overruns the box.
    """
    line, cells, pending = 0, cells0, False
    # Whether a WORD has been placed on the current line. `cells` used to serve as
    # that test, but cells0 is width the CALLER already emitted (the re-opened
    # paren), and that must count toward the wrap budget without making a leading
    # space pending: a separator belongs between two words, and there is no word on
    # the line yet. Conflating the two put a space after every re-opened paren:
    # 157 of them across 144 strings, counted with control arguments consumed,
    # since the emitter writes PAREN_OPEN, then the re-opened style code, then the
    # space. Counting raw adjacency instead sees only the 95 with no style code.
    started = False
    placed = []
    for kind, val in tokens:
        if kind == 'w':
            ww = sum(W(chr(u)) for u in val)
            gap = W(chr(SPACE)) if pending else 0
            if ww > LINE_PX:
                # A single token wider than the entire line. The `cells and` guard
                # below placed it anyway when it landed at the start of a line, so
                # it ran off the right edge of the box. Capcom's long screams
                # ("MMMMMAAAAAAAAAAAAAAAA") carry no space to wrap at, and 59 of
                # them shipped clipped. Break by force instead.
                if cells:
                    line += 1; cells = 0
                pending = False
                for k, piece in enumerate(_chunk(val)):
                    if k:
                        line += 1
                    placed.append((kind, piece, line, False))
                    cells = sum(W(chr(u)) for u in piece)
                started = True
            elif cells and cells + gap + ww > LINE_PX:
                line += 1; cells = ww; pending = False
                placed.append((kind, val, line, False))
                started = True
            else:
                placed.append((kind, val, line, pending))
                cells += gap + ww; pending = False
                started = True
        elif kind == 's':
            if started: pending = True
            placed.append((kind, val, line, False))
        elif kind == 'br':
            placed.append((kind, val, line, False))
            line += 1; cells = 0; pending = False; started = False
        else:
            placed.append((kind, val, line, False))
    return placed, line + 1, cells, pending, started


def _layout(tokens, cells0=0):
    """(tokens_with_lines, line_count); see _layout_full for the end state too."""
    placed, nlines = _layout_full(tokens, cells0)[:2]
    return placed, nlines

PUNCT = set('.,!?;:')
# A box break reads best just after punctuation, or just before a word that opens a
# new clause. Without this the split lands mid-phrase ("well-reasoned" / "connections").
CLAUSE = {'if','and','but','so','then','when','while','because','though','although',
          'since','unless','or','yet','that','which','who','after','before','until',
          'as','however','therefore','still','instead','plus','also'}

def _boxes(nlines, ends=None):
    """Split nlines across as few boxes as possible, as evenly as possible. When a
    line adjacent to the balanced split point ends on punctuation, prefer that - it
    reads far better than cutting a phrase in half."""
    n = max(1, -(-nlines // BOX_LINES))
    base, extra = divmod(nlines, n)
    sizes = [base + (1 if k < extra else 0) for k in range(n)]
    if not ends or n < 2:
        return sizes
    stops, acc = [], 0
    for sz in sizes[:-1]:
        acc += sz; stops.append(acc)
    for idx, st in enumerate(stops):
        if ends.get(st - 1): continue                 # already a clean break
        lo = stops[idx-1] + 1 if idx else 1
        hi = (stops[idx+1] if idx + 1 < len(stops) else nlines) - 1
        best = None
        for cand in range(max(lo, st - 1), min(hi, st + 1) + 1):
            if cand - lo + 1 > BOX_LINES or (hi - cand) + 1 > BOX_LINES: continue
            if ends.get(cand - 1) and (best is None or abs(cand - st) < abs(best - st)):
                best = cand
        if best: stops[idx] = best
    out, prev = [], 0
    for st in stops + [nlines]:
        out.append(st - prev); prev = st
    return out

def _opens_with_close(chunk):
    """True when the first style code in a chunk is the CLOSER, so re-opening the span
    across the break would wrap {E040} in an opener around nothing - two wasted units and
    no visual change. Only leading control tokens count: a word means the term really does
    continue into this box and must keep its colour."""
    for kind, val in chunk:
        if kind == 'w':
            return False
        if kind == 'c':
            for c in val:
                if c in STYLE_CLOSERS: return True
                if c in STYLE_ON: return False
    return False


def _rows(tokens):
    """Split a token list at its 'br' tokens, and also wherever a {E20D} row
    starts mid-buffer after real dialogue.

    A place/date card used to always be its OWN buf - {E106} flushed a box
    right before the leading run of scene-setup codes that leads into
    {E20D}, so that run was always the first thing _split_card_rows ever
    saw. Now that {E106} no longer flushes, a card can arrive stuck onto the
    end of the dialogue that precedes it, with no 'br' between them - and
    _is_layout_row(row) looks at a row's FIRST token, so a row starting with
    dialogue WORDS never even reaches the {E20D} later in it; the card
    never gets split. Hold a run of trailing control/index tokens in
    `pending` rather than committing it to the current row - if it turns out
    to lead into a {E20D}, close the row before it and start the new one
    from `pending`, exactly as if a 'br' had been there."""
    rows, cur, pending = [], [], []
    for t in tokens:
        kind, val = t
        if kind == 'br':
            rows.append(cur + pending); cur, pending = [], []
        elif kind == 'c' and LAYOUT_ROW in val and cur:
            rows.append(cur); cur, pending = pending + [t], []
        elif kind in ('c', 'n'):
            pending.append(t)
        else:                                   # 'w' or 's': not a boundary
            cur += pending + [t]; pending = []
    rows.append(cur + pending)
    return rows

def _is_layout_row(row):
    """True when an {E20D} comes before the row's first word."""
    for kind, val in row:
        if kind == 'w': return False
        if kind == 'c' and LAYOUT_ROW in val: return True
    return False

def _split_at_sep(row):
    """(head, tail) at the row's first ' - ', both halves one line wide, else None."""
    for k in range(1, len(row) - 1):
        if (row[k] == ('w', [CARD_SEP]) and row[k - 1][0] == 's'
                and row[k + 1][0] == 's'):
            head = row[:k - 1]
            tail = [('c', [LAYOUT_ROW])] + row[k + 2:]
            if _layout(head)[1] == 1 and _layout(tail)[1] == 1:
                return head, tail
            return None
    return None

TITLE_DASHES = [CARD_SEP, CARD_SEP]      # '-- Testimony --' rows are titles, not places

# A title row's second line should break at a natural phrase boundary rather than
# wherever the generic greedy wrap happens to run out of room (which could leave a
# single word, or even the closing dashes alone, on line 2). Decided 2026-09-26:
# among every break between words
# where both resulting lines fit LINE_PX, prefer one that falls right before a word
# in this set - a preposition reads as the start of a new phrase - and among those,
# the one whose longer line is shortest; failing that, just the shortest-longer-line
# break overall. Ordinary English function words, not game text.
TITLE_BREAK_WORDS = {'of', 'in', 'about', 'while', 'to', 'on', 'at',
                      'for', 'with', 'from', 'into'}

def _row_px(chunk):
    """Pixel width of `chunk` laid out as a single line - the same gap/width rule
    _layout uses (a pending space only costs anything once a following word is
    placed), so a candidate's width here always matches what _layout would compute
    for it as an independent one-line row."""
    total, pending = 0, False
    for kind, val in chunk:
        if kind == 'w':
            gap = W(chr(SPACE)) if pending else 0
            total += gap + sum(W(chr(u)) for u in val)
            pending = False
        elif kind == 's':
            pending = True
    return total

def _word_text(val):
    """A word token's value, decoded back to lowercase ASCII with its surrounding
    punctuation stripped, for matching against TITLE_BREAK_WORDS."""
    s = ''.join(chr(u - 0xFF01 + 0x21) if 0xFF01 <= u <= 0xFF5E else chr(u) for u in val)
    return s.strip('.,!?;:“”()').lower()

def _title_break(tokens, words):
    """(line1_tokens, line2_tokens) for the best candidate break, or None if no
    candidate leaves both lines within LINE_PX. Every candidate splits right before
    one of `words[1:]`. The opening and closing dashes are word tokens of their own,
    so a break that would leave either line holding only the dashes is skipped."""
    best = None            # (is_preferred, longer_px, line1, line2)
    for i in range(1, len(words)):
        if i == 1 and tokens[words[0]][1] == TITLE_DASHES:
            continue
        if i == len(words) - 1 and tokens[words[-1]][1] == TITLE_DASHES:
            continue
        line1 = tokens[:words[i]]
        while line1 and line1[-1][0] == 's':
            line1 = line1[:-1]
        line2 = tokens[words[i]:]
        if _layout(line1)[1] != 1 or _layout(line2)[1] != 1:
            continue
        longer = max(_row_px(line1), _row_px(line2))
        preferred = _word_text(tokens[words[i]][1]) in TITLE_BREAK_WORDS
        cand = (preferred, longer, line1, line2)
        if best is None:
            best = cand
        elif preferred and not best[0]:
            best = cand
        elif preferred == best[0] and longer < best[1]:
            best = cand
    if best is None:
        return None
    return best[2], best[3]

def _break_title_row(tokens):
    """A centred '-- title --' row too long for one line breaks at a natural
    phrase boundary (TITLE_BREAK_WORDS), not wherever the generic greedy wrap
    happens to fit the most words - which could leave the closing '--' alone on
    line 2 (7 testimony titles did under the old rule). Untouched when the row
    already fits on one line, or no candidate break fits both lines (falls back
    to the ordinary wrap in that case)."""
    words = [k for k, (kind, _) in enumerate(tokens) if kind == 'w']
    if len(words) < 3 or tokens[words[0]][1][:2] != TITLE_DASHES:
        return tokens
    if tokens[words[-1]][1] != TITLE_DASHES or not _is_layout_row(tokens):
        return tokens
    if 'br' in (kind for kind, _ in tokens):
        return tokens
    if _layout(tokens)[1] <= 1:
        return tokens
    split = _title_break(tokens, words)
    if split is None:
        return tokens
    line1, line2 = split
    return line1 + [('br', None), ('c', [LAYOUT_ROW])] + line2

def _split_card_rows(tokens):
    """Place rows split at their ' - ' onto a second {E20D} row, when both halves fit on
    one line and the result still fits one box. Two shapes carry places:
      date/time cards: the first row is the date, every later {E20D} row is the place;
      place labels ({E226}...{E229}): the whole message is one {E20D} row.
    A '-- title --' row and anything else is returned unchanged."""
    rows = _rows(tokens)
    if len(rows) == 1:
        row = rows[0]
        first = next((v for k, v in row if k == 'w'), None)
        if not _is_layout_row(row) or first is None or first[:2] == TITLE_DASHES:
            return tokens
        cut = _split_at_sep(row)
        return tokens if cut is None else cut[0] + [('br', None)] + cut[1]
    if not all(_is_layout_row(r) for r in rows[1:]):
        return tokens
    out_rows = [rows[0]]
    budget = BOX_LINES - len(rows)
    for row in rows[1:]:
        cut = _split_at_sep(row) if budget > 0 else None
        if cut:
            out_rows += list(cut); budget -= 1
        else:
            out_rows.append(row)
    out = []
    for i, r in enumerate(out_rows):
        if i: out.append(('br', None))
        out.extend(r)
    return out

def _cur_line_start(seq, start=0):
    """Index in `seq` where its last emitted display line begins, scanning
    FORWARD from `start` (a boundary known to fall between whole units, never
    inside a control code's own arguments - every caller passes chunk_start,
    which convert() only ever advances right after appending a complete
    sequence). Walks arity-aware for the same reason _line_width does: 0x0A
    is a common ARGUMENT value (E101 carries it 2,098 times in the corpus,
    E12F 1,079, 80+ other codes at least once), so a backward scan for a bare
    0x0A - the first version of this helper - could stop on an argument unit
    instead of a real line break and report a line start that was never one."""
    i, n = start, len(seq)
    last = start
    while i < n:
        v = seq[i]
        if CTRL(v):
            i += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        if v == 0x0A:
            i += 1
            last = i
            continue
        i += 1
    return last

def _count_line_breaks(seq, start=0):
    """Real line breaks in `seq` from `start`, walked arity-aware like
    _cur_line_start, so a 0x0A that is a control code's argument never counts."""
    i, n, count = start, len(seq), 0
    while i < n:
        v = seq[i]
        if CTRL(v):
            i += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        if v == 0x0A:
            count += 1
        i += 1
    return count


def _line_width(seq):
    """Plain px sum of a slice already emitted to the output stream. Walks
    ARGS-aware (like every other width walker in this project) so a control
    code's own ARGUMENT units - plain small integers, not in the control
    range - are skipped along with the code itself rather than priced as if
    they were text glyphs; missing this inflated a line by ~7px per argument
    unit skipped over (found 2026-09-27: a box-open run of {E100}/{E101}/
    {E107} carries 4 such units before any real text, which was enough on its
    own to push several genuinely-fitting lines over LINE_PX and split them
    for no reason)."""
    total = 0
    i, n = 0, len(seq)
    while i < n:
        v = seq[i]
        if CTRL(v):
            i += 1 + ARGS.get(v, DEFAULT_ARGS)
            continue
        total += W(chr(v))
        i += 1
    return total


# SCREAMS WITH A NEWLINE IN THE MIDDLE. Capcom's long screams ("OOOOOOOOOOOOOOOOOOOOOOOO")
# hold hard newlines with no space on either side, placed to suit the Switch's wider
# box. The ordinary rule below turns every newline into a space, and _layout() sets
# that space inline whenever the next piece still fits on the row, so on the DS a 6 px
# gap appeared in the middle of the scream ("AAAAAAAAAAAAAA AAAAAAAAAAAA"; a player
# reported it in Wang's and Knight's breakdowns, entries 27 and 32).
#
# WHICH NEWLINES. The letters-only word on each side of the newline (control codes and
# their arguments skipped, and they may sit between the two halves) must contain a run
# of three or more identical letters, either case. Across every newline the build
# converts, that selects only screams and growls ("OOOO|OOOO", "RRRRGGGGHHHH|GGGHRHRR");
# "too" / "often", "chess" / "set" and "Hmmm" / "That" have no such run on both sides.
# This is proven on this script's newlines only, not in general: pairs such as
# "Shhh" / "Hmmm" or "Zzz" / "zzz" would also be joined. Re-check the hit list if the
# input text changes.
#
# WHAT HAPPENS. The newline is dropped (no break, no space), so the scream is one run.
# Only the message boxes that hold such a newline are laid out again; every other box
# of the message keeps exactly the layout and page breaks it had without the rule (see
# _drop_scream_marks and the relay step in convert()), so text around a scream never
# moves to another box.
SCREAM_NL_FIX = True
SCREAM_RUN_MIN = 3
# BOXES WITH NO MID-SCREAM NEWLINE. A scream in a message that Capcom wrote without a newline
# in it (a letters-only word with three identical letters in a row, plus the letters-only words
# joined to it through control codes) is still cut wherever the greedy layout runs out of row,
# which left 21 letters over 7 in one box. When it is wider than a row it gets the same even
# spread over the rows as a relaid scream (_balance_unmarked), over no more rows than the box
# has; a box that would need more rows keeps its layout. Boxes without such a scream are untouched.
SCREAM_AUTO_FIX = True
_SCREAM = 'scream'      # val of the ('s', _SCREAM) token a mid-scream newline leaves


def _scream_newlines(units):
    """Positions in units of the 0x0A that sit inside a scream (see SCREAM_NL_FIX)."""
    if not SCREAM_NL_FIX:
        return set()
    text, i, n = [], 0, len(units)
    while i < n:                    # positions of text units: no codes, no arguments
        if CTRL(units[i]):
            v = units[i]; i += 1
            for _ in range(ARGS.get(v, DEFAULT_ARGS)):
                if i < n and not CTRL(units[i]):
                    i += 1
        else:
            text.append(i); i += 1
    def letter(u):
        return 0x41 <= u <= 0x5A or 0x61 <= u <= 0x7A
    def has_run(ks):                # three identical letters in a row among text indices ks
        run, prev = 0, None
        for k in ks:
            c = units[text[k]] | 0x20
            run = run + 1 if c == prev else 1
            prev = c
            if run >= SCREAM_RUN_MIN:
                return True
        return False
    found = set()
    for k in range(1, len(text) - 1):
        if units[text[k]] != 0x0A:
            continue
        if not (letter(units[text[k - 1]]) and letter(units[text[k + 1]])):
            continue
        lo = k - 1
        while lo - 1 >= 0 and letter(units[text[lo - 1]]):
            lo -= 1
        hi = k + 1
        while hi + 1 < len(text) and letter(units[text[hi + 1]]):
            hi += 1
        if has_run(range(lo, k)) and has_run(range(k + 1, hi + 1)):
            found.add(text[k])
    return found


# HYPHENATED COMPOUNDS CUT BY A NEWLINE. Capcom's Switch box breaks a line inside a
# hyphenated compound ("long-" / "standing", "muddle-" / "headed"). The ordinary rule
# turns that newline into a space, so the DS showed "long- standing" in the middle of a
# row (seen in the 1.11.0 ROM: bank 64 str 0, bank 135 str 7).
#
# WHICH NEWLINES. A 0x0A whose left text neighbour (control codes and their arguments
# skipped) is one "-" that directly follows a letter, and whose right text neighbour is a
# letter, with no box-ending code in between. It is dropped, so the compound is one word
# ("long-standing"), unless the joined word would be wider than a row (see _joined_px).
# In this build's input five newlines have the shape and four are joined (64/0, 135/7,
# 243/0, 322/14); 225/1 joins to 347 px and keeps Capcom's break.
#
# NOT "--". Capcom writes a dash as "word -- word" (counted: of 777 inline "--" with a
# word after it in the same box, 773 have a space), so the space a newline becomes after
# "--" is the house style and those 82 newlines are left alone.
#
# WHERE A ROW MAY BREAK. A joined compound, and any word wider than a whole row that holds
# a hyphen, may break right after a hyphen (hyphen stays at the row end, no space added),
# at the last hyphen that fits. A stutter ("B-But", "W-WAAA": one letter, hyphen, the same
# letter) is never a break point. Where no hyphen fits, the word is laid out exactly as
# before. Words that are neither joined nor wider than a row are not touched.
#
# NOT WHEN TOO WIDE. If the two halves joined would be wider than a whole row (225/1,
# "Soon-to-Be-Ex-Prosecutor-" / "Turned-Ex-Prosecutor!", 347 px), the newline is left as it
# was: Capcom's own break already lands after a hyphen there, and joining would only move
# it to a worse place.
#
# Like the scream rule, only the boxes that hold a joined newline or such a long word are
# laid out again (relay step in convert()); every other box keeps the layout it had.
HYPHEN_NL_FIX = True
_HYPHEN = 'hyphen'      # val of the ('s', _HYPHEN) token a joinable hyphen newline leaves
_HYPHEN_U = 0xFF0D      # the converted "-"


def _hyphen_newlines(units):
    """Positions in units of the 0x0A that follow a compound's hyphen (see HYPHEN_NL_FIX)."""
    if not HYPHEN_NL_FIX:
        return set()
    text, between, pend, i, n = [], [], [], 0, len(units)
    while i < n:                    # text units, with the codes that sit in front of each
        v = units[i]
        if CTRL(v):
            pend.append(v); i += 1
            for _ in range(ARGS.get(v, DEFAULT_ARGS)):
                if i < n and not CTRL(units[i]):
                    i += 1
        else:
            text.append(i); between.append(pend); pend = []; i += 1
    found = set()
    for k in range(2, len(text) - 1):
        if units[text[k]] != 0x0A or units[text[k - 1]] != 0x2D:
            continue
        if not (LETTER(units[text[k - 2]]) and LETTER(units[text[k + 1]])):
            continue
        if any(c in RESET for c in between[k] + between[k + 1]):
            continue                # the newline sits across a box end: not one compound
        if _joined_px(units, text, between, k) > LINE_PX:
            continue                # wider than a row once joined: Capcom's break stays
        found.add(text[k])
    return found


def _joined_px(units, text, between, k):
    """Width in px of the two words either side of the newline text[k] if they were one
    (a word ends at a space, a newline or a control code)."""
    def px(u):
        if u == 0x22: return W(chr(DQ_OPEN))
        if u in (0x27, 0x2019): return W(chr(APOS))
        return sum(W(c) for c in _fw(chr(u)))
    total = 0
    j = k - 1
    while j >= 0 and units[text[j]] not in (0x20, 0x09, 0x0A, 0):
        total += px(units[text[j]])
        if between[j]:
            break
        j -= 1
    j = k + 1
    while j < len(text) and units[text[j]] not in (0x20, 0x09, 0x0A, 0):
        total += px(units[text[j]])
        j += 1
        if j < len(text) and between[j]:
            break
    return total


def _alnum_u(u):
    return 0xFF21 <= u <= 0xFF3A or 0xFF41 <= u <= 0xFF5A or 0xFF10 <= u <= 0xFF19


def _hyphen_breaks(val):
    """Prefix lengths of the converted word val that end right after a hyphen between two
    letters or digits, where a row may break. A stutter ("B-But": one letter, a hyphen,
    the same letter) is not one."""
    out = []
    for k in range(1, len(val) - 1):
        if val[k] != _HYPHEN_U:
            continue
        a, b = val[k - 1], val[k + 1]
        if not (_alnum_u(a) and _alnum_u(b)):
            continue
        if (_scream_letter(a) and _scream_letter(b) and (a ^ b) & 0x1F == 0
                and (k == 1 or not _alnum_u(val[k - 2]))):
            continue
        out.append(k + 1)
    return out


class _HyphenUnits(list):
    """Units of a compound that was joined across a newline (it may break after a hyphen)."""


def _tw(val):
    return sum(W(chr(u)) for u in val)


def _split_hyphen(val, cells, pending):
    """val cut into pieces for a row that already holds `cells` px (and a pending space):
    each piece ends right after a hyphen, the first one as far along as still fits the
    row, the next ones on fresh rows. A word that fits whole is returned as it is, and where
    no hyphen fits on a fresh row the rest is force-broken as _layout_full always did."""
    gap = W(chr(SPACE)) if pending else 0
    pieces, rest = [], list(val)
    while True:
        w = _tw(rest)
        if (not cells and w <= LINE_PX) or cells + gap + w <= LINE_PX:
            pieces.append(rest)
            return pieces
        fit = [c for c in _hyphen_breaks(rest) if cells + gap + _tw(rest[:c]) <= LINE_PX]
        if fit:
            pieces.append(rest[:fit[-1]]); rest = rest[fit[-1]:]
            cells, gap = 0, 0
        elif cells:
            cells, gap = 0, 0       # nothing fits what is left of this row: start a row
        else:
            pieces.extend(_chunk(rest))
            return pieces


def _break_hyphens(tokens):
    """tokens with every joined compound, and every word wider than a row that holds a
    hyphen, cut into pieces at hyphens (see _split_hyphen). The pieces are separate words
    with no space between them, so _layout() puts each one where _split_hyphen decided."""
    out = []
    for kind, val in tokens:
        if (kind == 'w' and (isinstance(val, _HyphenUnits) or _tw(val) > LINE_PX)
                and _hyphen_breaks(val)):
            _p, _n, cells, pending, _s = _layout_full(out)
            out.extend(('w', piece) for piece in _split_hyphen(val, cells, pending))
        else:
            out.append((kind, val))
    return out


def _is_mark(t):
    """A space token that stands for a newline the relay step will take out."""
    return t[0] == 's' and (t[1] is _SCREAM or t[1] is _HYPHEN)


class _ScreamUnits(list):
    """Units of a word that belongs to a scream (it met a mid-scream newline)."""


def _drop_scream_marks(tokens):
    """The same tokens with each marked newline removed and the two words it sat between
    joined into one. For a scream, every word next to a removed newline (nearest word on
    either side, control codes between are skipped) comes back as _ScreamUnits; a joined
    hyphenated compound comes back as _HyphenUnits."""
    out = []
    for t in tokens:
        out.append(None if _is_mark(t) else t)
    res, at, k = [], [], 0
    while k < len(out):
        t = out[k]
        if t is None:
            if tokens[k][1] is _HYPHEN:
                if (res and res[-1][0] == 'w' and k + 1 < len(out)
                        and out[k + 1] is not None and out[k + 1][0] == 'w'):
                    res[-1] = ('w', _HyphenUnits(res[-1][1] + out[k + 1][1])); k += 2
                    continue
                k += 1
                continue
            at.append(len(res))
            if (res and res[-1][0] == 'w' and k + 1 < len(out)
                    and out[k + 1] is not None and out[k + 1][0] == 'w'):
                res[-1] = ('w', _ScreamUnits(res[-1][1] + out[k + 1][1])); k += 2
                continue
            k += 1
            continue
        res.append(t); k += 1
    for pos in at:
        for rng in (range(pos - 1, -1, -1), range(pos, len(res))):
            for q in rng:
                if res[q][0] == 'w':
                    if not isinstance(res[q][1], _ScreamUnits):
                        res[q] = ('w', _ScreamUnits(res[q][1]))
                    break
                if res[q][0] != 'c':
                    break
    return res


def _scream_letter(u):
    return 0xFF21 <= u <= 0xFF3A or 0xFF41 <= u <= 0xFF5A


def _scream_word(val):
    """A word made only of letters and !/? (what a scream is written with)."""
    return bool(val) and all(_scream_letter(u) or u in (0xFF01, 0xFF1F) for u in val)


def _balance_cuts(lw, punct, first_px, nrows, tail_px=0):
    """Letter ordinals where rows 1.. begin when the letters (widths lw; punct marks
    !/?) are spread over nrows rows as evenly as the 240 px limit allows: the smallest
    row capacity C that fits them in nrows rows (the first row already holds first_px
    of earlier words). A row that holds a !/? run starts with at least two letters
    before it. None when that cannot be done in nrows rows."""
    m = len(lw)
    total = sum(lw)
    lo = max(-(-(total + first_px) // nrows), first_px + lw[0])
    for cap in range(lo, LINE_PX + 1):
        cuts, px = [], first_px
        for i, w in enumerate(lw):
            if i and px + w > cap:
                cuts.append(i); px = 0
            px += w
        if len(cuts) + 1 != nrows:
            continue
        if tail_px and sum(lw[cuts[-1] if cuts else 0:]) + (0 if cuts else first_px) + tail_px > cap:
            continue                # the words after the scream share its last row
        fixed, prev = [], 0
        for k, j in enumerate(cuts):
            nxt = cuts[k + 1] if k + 1 < len(cuts) else m
            q = j
            while q < nxt and not punct[q]:
                q += 1
            if q < nxt and q - j < 2:
                j -= 2 - (q - j)
            if j <= prev:
                break
            fixed.append(j); prev = j
        else:
            starts = [0] + fixed
            ends = fixed + [m]
            sums = [sum(lw[a:b]) + (first_px if r == 0 else 0) + (tail_px if b == m else 0)
                    for r, (a, b) in enumerate(zip(starts, ends))]
            if max(sums) <= LINE_PX and all(b > a for a, b in zip(starts, ends)):
                return fixed
    return None


def _fill_run(prefix, run, want_rows=None, tail_px=0):
    """Lay one scream (words and control codes, no spaces) out as a single run of
    letters, over the fewest rows that hold it, spread evenly over them (a row is a
    forced break, not a wrap). Control codes stay in
    front of the letter they precede, in the same order. A row never ends between a
    letter and the !/? that follows it. The run starts on the row `prefix` left off
    on, after the space that was pending there. Returns tokens whose pieces are cut
    exactly at the rows, so _layout() puts every piece where this function did."""
    cells, pending = 0, False
    if prefix:
        _p, _n, cells, pending, _s = _layout_full(prefix)
    items = []
    for kind, val in run:
        if kind == 'c':
            items.append(('c', val))
        else:
            items.extend(('u', u) for u in val)
    letters = [it[1] for it in items if it[0] == 'u']
    if not letters:
        return list(run)
    gap = W(chr(SPACE)) if pending else 0
    if cells and cells + gap + W(chr(letters[0])) > LINE_PX:
        cells, gap = 0, 0
    rows, codes = [[]], []
    first_px = cells + gap
    rowpx, rowletters = first_px, 0
    PUNCT_U = (0xFF01, 0xFF1F)
    for it in items:
        if it[0] == 'c':
            codes.append(it)
            continue
        u = it[1]
        w = W(chr(u))
        if rowletters and rowpx + w > LINE_PX:
            moved = []
            if u in PUNCT_U:
                # keep the !/? with the letter before it: take back the punctuation
                # already on this row and one letter (with the codes in front of it)
                row = rows[-1]
                k = len(row)
                while k > 0 and (row[k - 1][0] == 'c' or row[k - 1][1] in PUNCT_U):
                    k -= 1
                if k > 0:
                    k -= 1                       # the letter itself
                    while k > 0 and row[k - 1][0] == 'c':
                        k -= 1                   # and the codes in front of it
                    if any(x[0] == 'u' for x in row[:k]):
                        moved = row[k:]
                        del row[k:]
            rows.append(moved)
            rowpx = sum(W(chr(x[1])) for x in moved if x[0] == 'u')
            rowletters = sum(1 for x in moved if x[0] == 'u')
        rows[-1].extend(codes); codes = []
        rows[-1].append(it)
        rowpx += w
        rowletters += 1
    rows[-1].extend(codes)
    # The rows above are the fewest that hold the scream (greedy). Spread the same
    # letters evenly over that many rows so no row is a widow; where that cannot be
    # done in as few rows, keep the greedy rows.
    balanced = False
    if len(rows) > 1:
        lw = [W(chr(it[1])) for it in items if it[0] == 'u']
        punct = [it[1] in PUNCT_U for it in items if it[0] == 'u']
        cuts = _balance_cuts(lw, punct, first_px,
                             max(len(rows), want_rows) if want_rows else len(rows), tail_px)
        if cuts is not None:
            rows, codes, k = [[]], [], 0
            for it in items:
                if it[0] == 'c':
                    codes.append(it)
                    continue
                if k in cuts:
                    rows.append([])
                rows[-1].extend(codes); codes = []
                rows[-1].append(it)
                k += 1
            rows[-1].extend(codes)
            balanced = True
    out = []
    for ri, row in enumerate(rows):
        if balanced and ri:
            out.append(('br', None))        # the row ends here, whatever room is left
        piece = []
        for it in row:
            if it[0] == 'u':
                piece.append(it[1])
            else:
                if piece:
                    out.append(('w', piece)); piece = []
                out.append(('c', it[1]))
        if piece:
            out.append(('w', piece))
    return out


def _has_run3(val):
    """A letters-only word with three identical letters in a row (either case)."""
    run, prev = 0, None
    for u in val:
        if not _scream_letter(u):
            run, prev = 0, None
            continue
        c = u - 0x20 if u >= 0xFF41 else u
        run = run + 1 if c == prev else 1
        prev = c
        if run >= SCREAM_RUN_MIN:
            return True
    return False


def _fill_screams(tokens, auto=False, want_rows=None, tails=None, info=None):
    """tokens with every scream (see _fill_run) cut into rows. A scream is the words
    that met a mid-scream newline plus the letters-only words joined to them through
    control codes with no space between. With auto=True the scream is instead found by
    its letters (a letters-only word holding three identical letters in a row, plus the
    letters-only words joined to it through codes) and kept only when it is wider than
    a row, i.e. when the layout has to break it. want_rows is not passed by any caller
    in this build (kept for a box that must keep a fixed row count; untested)."""
    n = len(tokens)
    inrun = [False] * n
    for i, t in enumerate(tokens):
        if t[0] == 'w' and (isinstance(t[1], _ScreamUnits)
                            or (auto and _scream_word(t[1]) and _has_run3(t[1]))):
            inrun[i] = True
            for step in (-1, 1):
                j = i + step
                while 0 <= j < n and (tokens[j][0] == 'c'
                                      or (tokens[j][0] == 'w' and _scream_word(tokens[j][1]))):
                    inrun[j] = True
                    j += step
    i = 0
    while i < n:                        # a run starts and ends on a word, not on a code
        if not inrun[i]:
            i += 1
            continue
        j = i
        while j < n and inrun[j]:
            j += 1
        while i < j and tokens[i][0] == 'c':
            inrun[i] = False; i += 1
        k = j - 1
        while k >= i and tokens[k][0] == 'c':
            inrun[k] = False; k -= 1
        i = j
    old_placed = None
    if auto:
        _pl = _layout(tokens)[0]
        old_placed = _pl if len(_pl) == n else None
    out, i = [], 0
    while i < n:
        if not inrun[i]:
            out.append(tokens[i]); i += 1
            continue
        j = i
        while j < n and inrun[j]:
            j += 1
        run = tokens[i:j]
        if auto and sum(_tw(v) for k, v in run if k == 'w') <= LINE_PX:
            out.extend(run)             # fits one row: the layout never breaks it
        else:
            tail = 0
            if tails is not None and len(info) < len(tails):
                tail = tails[len(info)]
            elif auto and old_placed is not None:
                # words after the scream that shared its last row in the greedy layout
                row = old_placed[j - 1][2]
                for q in range(j, n):
                    if old_placed[q][2] != row:
                        break
                    if tokens[q][0] == 'w':
                        tail += _tw(tokens[q][1]) + (W(chr(SPACE)) if old_placed[q][3] else 0)
            start = len(out)
            out.extend(_fill_run(out, run, want_rows, tail))
            if info is not None:
                info.append((start, len(out), tail))
        i = j
    return out


def _balance_unmarked(chunk):
    """One box (a chunk of tokens) that holds a scream the layout has to break but no
    mid-scream newline: the scream is laid out as a relaid one is, over the fewest rows
    that hold it. The words that follow a scream on its last row take part of that row,
    so their width is measured on the new layout and the balance repeated until it
    settles (at most four rounds). A box that would need MORE rows than it has now is
    left as it was. (new_tokens, note): note is None when the box was left alone."""
    old_rows = _layout(chunk)[1]
    info = []
    new = _fill_screams(chunk, auto=True, info=info)
    if new == chunk:
        return chunk, None
    for _round in range(4):
        rows = _layout(new)[1]
        placed = _layout(new)[0]
        if rows > old_rows or len(placed) != len(new):
            return chunk, 'kept: %d rows -> %d' % (old_rows, rows)
        tails = []
        for s, e, t in info:
            row, tail = placed[e - 1][2], 0
            for q in range(e, len(new)):
                if placed[q][2] != row:
                    break
                if new[q][0] == 'w':
                    tail += _tw(new[q][1]) + (W(chr(SPACE)) if placed[q][3] else 0)
            tails.append(tail)
        if all(abs(t - e[2]) <= 6 for t, e in zip(tails, info)):
            break
        info2 = []
        cand = _fill_screams(chunk, auto=True, tails=tails, info=info2)
        if _layout(cand)[1] > old_rows:
            break                       # keep the last layout that did not add a row
        new, info = cand, info2
    return new, 'balanced'


def refill_units(units):
    """A run of scream letters and control codes (with or without its old row breaks)
    laid out again from the start of a row, every row filled (see _fill_run). Used by
    tools/sentence_breaks.py when a moved page break puts a scream at the top of a box."""
    run, cur, i, n = [], [], 0, len(units)
    while i < n:
        v = units[i]
        if CTRL(v):
            if cur:
                run.append(('w', _ScreamUnits(cur))); cur = []
            tok = [v]; i += 1
            for _ in range(ARGS.get(v, DEFAULT_ARGS)):
                if i < n and not CTRL(units[i]):
                    tok.append(units[i]); i += 1
            run.append(('c', tok))
        else:
            if v != 0x0A:
                cur.append(v)
            i += 1
    if cur:
        run.append(('w', _ScreamUnits(cur)))
    placed, _n = _layout(_fill_run([], run))
    out, row = [], 0
    for kind, val, ln, sp in placed:
        while ln > row:
            row += 1; out.append(0x0A)
        if kind != 'br':
            out.extend(val)
    return out


def _split_rows(tokens, placed, nlines, nb):
    """tokens cut into nb boxes at row boundaries, rows shared out as evenly as
    possible (earlier boxes get the extra row), each cut moved back over the control
    codes that stand in front of the first word of the new box. None when the
    placed list does not line up with the tokens (a word was force-broken)."""
    if len(placed) != len(tokens):
        return None
    base, extra = divmod(nlines, nb)
    starts, row = [], 0
    for b in range(nb - 1):
        row += base + (1 if b < extra else 0)
        starts.append(row)
    cuts = []
    for r in starts:
        idx = next((q for q, pl in enumerate(placed) if pl[0] == 'w' and pl[2] >= r), None)
        if idx is None:
            return None
        while (idx > 0 and tokens[idx - 1][0] == 'c'
               and not any(v in STYLE_CLOSERS for v in tokens[idx - 1][1])):
            idx -= 1
        end = idx
        while end > 0 and tokens[end - 1][0] == 'br':
            end -= 1                    # the forced break is replaced by the box break
        cuts.append((end, idx))
    if [c[1] for c in cuts] != sorted(set(c[1] for c in cuts)) or (cuts and cuts[0][0] <= 0):
        return None
    parts, prev = [], 0
    for end, start in cuts:
        parts.append(tokens[prev:end]); prev = start
    parts.append(tokens[prev:])
    return parts


def _has_scream_mark(tokens):
    """True when the tokens hold a newline the relay step takes out (a mid-scream newline or
    a hyphenated compound's), or a word wider than a row that holds a hyphen (which the relay
    step may break after the hyphen)."""
    return any(_is_mark(t) or (HYPHEN_NL_FIX and t[0] == 'w' and _tw(t[1]) > LINE_PX
                               and _hyphen_breaks(t[1])) for t in tokens)


def selfcheck_scream_newlines():
    """Failures (a list of strings, empty when sound) of the scream-newline rule.
    Used by build.py --selftest and tools/test_dstext_scream.py."""
    global SCREAM_NL_FIX
    if not SCREAM_NL_FIX:
        return ['SCREAM_NL_FIX is off']
    def cv(units, **kw):
        return convert(units, **kw)[0]
    def u(s):
        return [ord(c) for c in s]
    bad = []
    scream = u('AAAAAAAA\nAAAAAAAA')
    if SPACE in cv(scream) or 0x0A in cv(scream):
        bad.append('mid-scream newline was not joined')
    if SPACE in cv(u('AAAA\n') + [0xE280] + u('AAAA')):
        bad.append('mid-scream newline across a control code was not joined')
    if SPACE in cv(u('NOOOO\nOOOOH!')):
        bad.append('NOOOO/OOOOH scream was not joined')
    if SPACE in cv(u('RRRRGGGGHHHH\nGGGHRHRRRR')):
        bad.append('mixed-letter growl (RRRRGGGGHHHH / GGGHRHRRRR) was not joined')
    for s in ('too\noften', 'chess\nset', 'Hmmm\nThat', 'HHHHHHH\nHEH', 'AAAAAAAA\n AAAAAAAA',
              'Hello there,\nfriend.'):
        if SPACE not in cv(u(s)) or 0x0A in cv(u(s)):
            bad.append('ordinary break was changed: %r' % s)
    if 0x0A not in cv(scream, hard_nl=True) or SPACE in cv(scream, hard_nl=True):
        bad.append('hard_nl=True no longer keeps a break')
    # boxes that hold no scream must keep the layout they have without the rule
    lead = u('Sergeant! Where exactly were Mr. Knight fingerprints found, the ones you '
             'mentioned in your report, and why did nobody say so earlier? ')
    msg = lead + [0x4F] * 60 + [0x0A] + [0x4F] * 60 + [0x0A] + [0x4F] * 30
    on = cv(msg)
    SCREAM_NL_FIX = False
    try:
        if SPACE not in cv(scream):
            bad.append('switch off did not restore the old behaviour')
        off = cv(msg)
    finally:
        SCREAM_NL_FIX = True
    cut = on.index(0xFF2F)          # the first scream letter (O)
    if on[:cut] != off[:off.index(0xFF2F)]:
        bad.append('text before a scream moved when the rule fired')
    # a scream with control codes inside is spread evenly over the fewest rows, no widow, codes kept in order
    code = 0xE1D1
    sc = u('NOOOOOOO') + [code] + [0x4F] * 30 + [0x0A] + [0x4F] * 5
    rows, row = [], []
    for v in cv(sc):
        if v == 0x0A:
            rows.append(row); row = []
        else:
            row.append(v)
    rows.append(row)
    letters = lambda r: [v for v in r if not CTRL(v)]
    px = lambda r: sum(W(chr(v)) for v in letters(r))
    if len(rows) < 2 or any(px(r) > LINE_PX for r in rows):
        bad.append('a scream row is over the line limit')
    elif len(rows) != -(-px([v for r in rows for v in r]) // LINE_PX):
        bad.append('a scream needs more rows than the fewest that hold it')
    elif max(px(r) for r in rows) - min(px(r) for r in rows) > W(chr(0xFF2F)):
        bad.append('scream rows are not evenly spread (a widow row)')
    flat = [v for r in rows for v in r]
    if flat.count(code) != 1 or flat.index(code) != 8 + 0:
        bad.append('a control code inside a scream moved')
    # a scream with no newline in it that the layout has to break is balanced too
    global SCREAM_AUTO_FIX
    def rows_of(units):
        rs, r = [], []
        for v in cv(units):
            if v == 0x0A:
                rs.append(r); r = []
            else:
                r.append(v)
        rs.append(r)
        return rs
    rs = rows_of(u('Hrngh... ') + [0x4F] * 43)
    pxs = [px(r) for r in rs]
    if len(rs) < 2 or max(pxs) - min(pxs) > W(chr(0xFF2F)):
        bad.append('a force-broken scream with no newline is not balanced')
    SCREAM_AUTO_FIX = False
    try:
        rs0 = rows_of([0x4F] * 43)
        if max(px(r) for r in rs0) - min(px(r) for r in rs0) <= W(chr(0xFF2F)):
            bad.append('switching the no-newline balance off changed nothing')
    finally:
        SCREAM_AUTO_FIX = True
    return bad


def selfcheck_hyphen_newlines():
    """Failures (a list of strings, empty when sound) of the hyphen-newline rule and the
    break-after-a-hyphen layout. Used by build.py --selftest and tools/test_dstext_scream.py."""
    global HYPHEN_NL_FIX
    if not HYPHEN_NL_FIX:
        return ['HYPHEN_NL_FIX is off']
    def cv(s, **kw):
        return convert([ord(c) for c in s], **kw)[0]
    def rows(out):
        """rows of an output stream, split at line breaks and box ends (codes kept in a row)"""
        res, cur, i, n = [], [], 0, len(out)
        while i < n:
            v = out[i]
            if CTRL(v):
                k = i + 1 + ARGS.get(v, DEFAULT_ARGS)
                if v in (WAIT_BREAK, AUTO_BREAK):
                    res.append(cur); cur = []
                else:
                    cur.extend(out[i:k])
                i = k
            elif v == 0x0A:
                res.append(cur); cur = []; i += 1
            else:
                cur.append(v); i += 1
        res.append(cur)
        return res
    def breaks_inside(out, word):
        """Row or box breaks that fall inside `word` (a converted word) in the output stream,
        as the unit just before each one; [] when the word is not found."""
        flat, i, n = [], 0, len(out)
        while i < n:
            v = out[i]
            if CTRL(v):
                i += 1 + ARGS.get(v, DEFAULT_ARGS)
                if v in (WAIT_BREAK, AUTO_BREAK):
                    flat.append(None)
            elif v == 0x0A:
                flat.append(None); i += 1
            else:
                flat.append(v); i += 1
        text = [v for v in flat if v is not None]
        for st in range(len(text) - len(word) + 1):
            if text[st:st + len(word)] == word:
                break
        else:
            return None
        seen, res = 0, []
        for k, v in enumerate(flat):
            if v is None:
                if st < seen < st + len(word):
                    res.append(flat[k - 1])
            else:
                seen += 1
        return res
    bad = []
    H = _HYPHEN_U
    # 1. a compound cut by a newline is one word again: never a space right after its hyphen
    for s in ('The Committee has a long-\nstanding relationship with the board.',
              'just a silly, muddle-\nheaded girl!'):
        out = cv(s)
        if any(out[i] == H and out[i + 1] == SPACE for i in range(len(out) - 1)):
            bad.append('hyphen newline left a space after the hyphen: %r' % s)
    # ... at a row end the break stays after the hyphen with no space added
    for n in range(1, 40):
        out = cv('x ' * n + 'long-\nstanding relationship')
        for i in range(len(out) - 1):
            if out[i] == H and out[i + 1] == SPACE:
                bad.append('space after a hyphen (filler %d)' % n)
        for r in rows(out)[1:]:
            if r and r[0] == SPACE:
                bad.append('row starts with a space (filler %d)' % n)
        if any(_line_width(r) > LINE_PX for r in rows(out)):
            bad.append('row over the limit (filler %d)' % n)
    # 2. a stutter is never broken at its hyphen, joined or not
    for word in ('B-But', 'W-WAAA', 'N-No', 'B-\nBut'):
        for n in range(1, 40):
            out = cv('x ' * n + word + ' I did not')
            if any(out[i] == H and out[i + 1] == 0x0A for i in range(len(out) - 1)):
                bad.append('stutter broken at its hyphen: %r after %d fillers' % (word, n))
    for word, want in (('B-But', []), ('W-WAAA', []), ('N-No', []), ('I-It', []), ('B-B-But', []),
                       ('long-standing', [5]), ('x-ray', [2]), ('keep-the-end', [5, 9]), ('A--B', [])):
        got = _hyphen_breaks([ord(_fw(c)) for c in word])
        if got != want:
            bad.append('break points of %r are %r, expected %r' % (word, got, want))
    # 2b. a compound that would be wider than a whole row once joined is not joined: Capcom's
    # newline stays a space, exactly as with the rule off (225/1)
    wide = 'Mr. ' + 'a' * 8 + '-' + 'b' * 8 + '-\n' + 'c' * 8 + '-' + 'd' * 8 + '!'
    on_w = cv(wide)
    HYPHEN_NL_FIX = False
    try:
        off_w = cv(wide)
    finally:
        HYPHEN_NL_FIX = True
    if on_w != off_w:
        bad.append('an over-wide joined compound was joined')
    if _hyphen_newlines([ord(c) for c in wide]):
        bad.append('over-wide compound is still a hyphen newline')
    if not _hyphen_newlines([ord(c) for c in 'a long-\nstanding thing']):
        bad.append('a compound that fits is no longer a hyphen newline')
    # 3. "--" keeps the space a newline becomes (Capcom writes "-- word")
    out = cv('It is true --\nall that')
    if not any(out[i] == H and out[i + 1] == H and out[i + 2] == SPACE for i in range(len(out) - 2)):
        bad.append('a newline after "--" no longer becomes a space')
    # 4. a word wider than a row that holds hyphens breaks after a hyphen, never inside a word
    long_word = 'keep-the-incriminating-evidence-close'
    for n in range(0, 14):
        out = cv('x ' * n + long_word + ' routine!')
        inside = breaks_inside(out, [ord(_fw(c)) for c in long_word])
        if inside is None:
            bad.append('long hyphenated word lost its letters (filler %d)' % n)
        elif any(u != H for u in inside):
            bad.append('long hyphenated word broken inside a word (filler %d)' % n)
        if any(_line_width(r) > LINE_PX for r in rows(out)):
            bad.append('row over the limit with a long hyphenated word (filler %d)' % n)
    # 5. nothing else moves: words without a hyphen, and short hyphenated words, lay out
    # exactly as with the rule off
    same = ('M' * 70 + ' end', 'Well, this would-be thing is a first-move case, a red-hooded man ' * 3,
            'x ' * 20 + 'would-be heir', 'The B-But W-WAAA stutter, and a flat-out lie.')
    on = [cv(s) for s in same]
    HYPHEN_NL_FIX = False
    try:
        if SPACE not in cv('a long-\nstanding thing'):
            bad.append('switch off did not restore the old behaviour')
        off = [cv(s) for s in same]
    finally:
        HYPHEN_NL_FIX = True
    for s, x, y in zip(same, on, off):
        if x != y:
            bad.append('text without an affected hyphen changed: %r' % s[:30])
    return bad


def _card_box_open_after_text(buf):
    """True when, after the last word in buf, the card's OWN box opener {E101}<FFFF> is already
    buffered. The source then carries the card in its own box (prose, {E106}, staging, {E101 FFFF},
    {E20D} rows), so the row-start split in convert() must not add a break of its own after the
    flushed buffer: it would land straight after {E101}<FFFF> and make an empty box that waits for
    A (issue 6, spt entry 4 string 4, the Gourd Lake card: the Begin Investigation banner froze
    behind it). The fan and the retail JP never close an {E101 FFFF} box straight away."""
    for k in range(len(buf) - 1, -1, -1):
        kind, tok = buf[k]
        if kind == 'w':
            return False
        if kind == 'c' and len(tok) > 1 and tok[0] == 0xE101 and tok[1] == 0xFFFF:
            return True
    return False


def convert(units, wrap=True, page=True, hard_nl='e20d'):
    """hard_nl: 'e20d' keeps a source newline as a line break only when {E20D} follows
    (location/date cards); True keeps every newline; False folds them all to spaces."""
    out, unmapped = [], set()
    dq_open = False

    def word_units(val):
        nonlocal dq_open
        parts = []
        for u in val:
            if u == 0x22:
                parts.append(chr(DQ_OPEN if not dq_open else DQ_CLOSE)); dq_open = not dq_open
            elif u in (0x27, 0x2019):
                parts.append(chr(APOS))
            else:
                parts.append(_fw(chr(u)))
        s = ''.join(parts)
        for ch in s:
            o = ord(ch)
            if not (0xFF01 <= o <= 0xFF60 or 0x3000 <= o <= 0x30FF
                    or 0x4E00 <= o <= 0x9FFF or 0x2010 <= o <= 0x203B or o < 0x80):
                unmapped.add(o)
        return [ord(c) for c in s]

    def split_tokens(tokens, nb):
        """Partition tokens into nb chunks at WORD boundaries, balanced by width and
        preferring a break just after punctuation. Splitting the LINE list instead
        strands a parenthetical's closing half on one line and its opening half
        on the next."""
        idx, cum, total = [], [], 0
        for k, (kind, val) in enumerate(tokens):
            if kind == 'w':
                total += sum(W(chr(u)) for u in val) + W(chr(SPACE))
                idx.append(k); cum.append(total)
        if len(idx) < nb: return [tokens]
        cuts = []
        for b in range(1, nb):
            target = total * b / nb
            window = total / nb * 0.35

            def _word_at(k):
                last = tokens[k][1][-1]
                ch = chr(last - 0xFF01 + 0x21) if 0xFF01 <= last <= 0xFF5E else chr(last)
                nxt = next((tokens[q][1] for q in range(k + 1, len(tokens))
                            if tokens[q][0] == 'w'), None)
                clause = False
                if nxt:
                    w = ''.join(chr(u - 0xFF01 + 0x21) if 0xFF01 <= u <= 0xFF5E else chr(u)
                                for u in nxt).strip('.,!?;:“”()').lower()
                    clause = w in CLAUSE
                return ch in PUNCT, clause

            best, best_score = None, None
            for j, k in enumerate(idx):
                d = abs(cum[j] - target)
                if d > window: continue
                is_punct, is_clause = _word_at(k)
                bonus = window * 0.8 if is_punct else (window * 0.7 if is_clause else 0)
                score = d - bonus
                if best_score is None or score < best_score:
                    best, best_score = k, score
            # RESCUE PASS. The window above is a fixed fraction of the segment
            # width, so a punctuation break sitting just past it can lose to a
            # bare word sitting inside it, even though the file's own stated
            # rule is to prefer punctuation - "widest fits" beats "best reads".
            # Only fires when the windowed search above found NOTHING with a
            # bonus (best has none), so it can only IMPROVE a currently
            # bonus-free pick; it never overrides a punctuation/clause break
            # already chosen inside the normal window, so already-verified
            # good breaks do not move.
            #
            # THE CAP IS WEAKER THAN IT LOOKS. Reach is capped at half this cut's
            # own segment width, which stops the rescue CROSSING a neighbouring
            # cut but not COINCIDING with one: cut b at target+0.5*seg and cut
            # b+1 at target-0.5*seg can be the same word index, and the
            # sorted(set(cuts)) below then yields one chunk FEWER than nb.
            # Measured by a refuter over 2,553 real dialogue messages at nb 2 to
            # 5: the rescue changed 1,664 splits, lost a punctuation break in 0 of
            # them, produced out-of-order cuts in 0, and COLLAPSED THE CHUNK
            # COUNT IN 9. It never reached the built ROM as a defect only because
            # the retry loop further down escalates nb and tries again - that is
            # luck, not a guarantee, so reject any rescue whose index is already
            # a cut b' < b chose (b runs in order, so a later cut is the one that
            # would collide and the one skipped).
            #
            # THAT GUARD DOES NOT MAKE sorted(set(cuts)) SAFE IN GENERAL, and do
            # not read it as if it does. Forcing nb 2 to 5 over the corpus still
            # collapses 1,219 times: 967 of those come from the `best is None`
            # min() fallback just below and 256 from the plain windowed pick.
            # What the guard achieves is that NONE of them originates in the
            # rescue any more. On the build's own nb values the collapse count is
            # 0 either way - a refuter confirmed the shipped jpn/spt.bin is
            # BYTE-IDENTICAL with this guard removed - so it is a no-op today
            # and kept only so the rescue cannot become the cause later.
            if best is not None and _word_at(best) == (False, False):
                reach = total / nb * 0.5
                taken = set(cuts)
                rescue, rescue_d = None, None
                for j, k in enumerate(idx):
                    d = abs(cum[j] - target)
                    if d > reach or d <= window: continue
                    if k + 1 in taken: continue
                    if _word_at(k)[0] and (rescue_d is None or d < rescue_d):
                        rescue, rescue_d = k, d
                if rescue is not None:
                    best = rescue
            if best is None:
                best = min(idx, key=lambda k: abs(cum[idx.index(k)] - target))
            c = best + 1
            # A source {E040}/{E042} sitting right at this cut belongs to the
            # text BEFORE the break, not after: box-end already resets the
            # style register (see the note above STYLE_OFF), so leaving a
            # closer as the first thing in the new box only ever matches
            # nothing there - possible now that a merged {E106} run can put
            # a real page break anywhere, including right before a closer
            # the source already carries. Fold it back.
            while c < len(tokens) and tokens[c][0] == 'c' and any(
                    v in STYLE_CLOSERS for v in tokens[c][1]):
                c += 1
            # Test the FOLDED cut against the ones already taken, not the
            # pre-fold candidate: the fold above can walk c forward onto a cut
            # an earlier b already claimed, and then sorted(set(cuts)) below
            # yields one chunk fewer than nb. Never happens in this corpus
            # (0 of 1,223 duplicate cuts were folded) so it is theoretical, but
            # checking before the fold instead of after is simply the wrong
            # place to check.
            if c in cuts and best is not None:
                c = best + 1
            cuts.append(c)
        chunks, prev = [], 0
        for c in sorted(set(cuts)):
            chunks.append(tokens[prev:c]); prev = c
        chunks.append(tokens[prev:])
        return [c for c in chunks if c]

    def emit(tokens, term):
        if not tokens:
            return
        if not wrap:
            for kind, val in _drop_scream_marks(tokens):
                if kind in ('c', 'w'): out.extend(val)
                elif kind == 'n': out.append(0)
                elif kind == 'br': out.append(0x0A)
                elif kind == 's': out.append(SPACE)
            return
        tokens = _break_title_row(_split_card_rows(tokens))
        _, nlines = _layout(tokens)
        nb = max(1, -(-nlines // BOX_LINES)) if page else 1
        chunks = [tokens]
        if nb > 1:
            for extra in range(0, 4):
                chunks = split_tokens(tokens, nb + extra)
                # KNOWN, measured, deliberately not fixed: this counts at cells0=0
                # while the emission below passes prefix_px for a re-opened paren,
                # so for a chunk after a break inside a thought the count can be one
                # line short of what is emitted. Passing the prefix here would change
                # box splitting for every parenthesised message, which needs its own
                # verification; the discrepancy does not currently bite (4-line boxes
                # number 217 in both the estimate and real-width builds).
                if all(_layout(c)[1] <= BOX_LINES for c in chunks): break
            # A trailing chunk of pure control codes would open a box, reopen the
            # parenthesis and close it again with nothing inside - a blank '()'
            # box the player has to click through. Fold any wordless chunk back.
            merged = []
            for c in chunks:
                if merged and not any(k == 'w' for k, _ in c): merged[-1] = merged[-1] + c
                else: merged.append(c)
            chunks = merged
        if _has_scream_mark(tokens):
            # Lay out again, with the scream and hyphen-compound newlines gone (and
            # a long hyphenated word cut after a hyphen), ONLY the boxes that hold
            # one. Every other box keeps the layout and page breaks it has above, so
            # the boxes before and after a scream are the ones the converter made
            # without this rule. Consecutive touched boxes are re-split together.
            relaid, ci = [], 0
            while ci < len(chunks):
                if not _has_scream_mark(chunks[ci]):
                    relaid.append(chunks[ci]); ci += 1
                    continue
                cj = ci
                while cj + 1 < len(chunks) and _has_scream_mark(chunks[cj + 1]):
                    cj += 1
                seg = _drop_scream_marks([t for c in chunks[ci:cj + 1] for t in c])
                # the scream itself becomes one run of letters filling every row;
                # the boxes keep the count they had, with whole rows in each
                seg = _fill_screams(seg)
                seg = _break_hyphens(seg)
                placed, nl = _layout(seg)
                nbs = max(1, -(-nl // BOX_LINES)) if page else 1
                parts = [seg]
                if page and nl > 1:
                    rows_parts = _split_rows(
                        seg, placed, nl, max(nbs, min(cj - ci + 1, nl)))
                    if rows_parts is not None and all(
                            _layout(c)[1] <= BOX_LINES for c in rows_parts):
                        parts = rows_parts
                        nbs = 1
                if nbs > 1:
                    for extra in range(0, 4):
                        parts = split_tokens(seg, nbs + extra)
                        if all(_layout(c)[1] <= BOX_LINES for c in parts): break
                    merged = []
                    for c in parts:
                        if merged and not any(k == 'w' for k, _ in c): merged[-1] = merged[-1] + c
                        else: merged.append(c)
                    parts = merged
                relaid.extend(parts)
                ci = cj + 1
            chunks = relaid
        if SCREAM_AUTO_FIX and page:
            # A scream in a box the relay did not touch (no mid-scream newline in its
            # message) is still cut wherever the greedy layout runs out of row. Spread
            # it over the box's own rows like the relaid ones. Boxes the relay laid out
            # carry forced row breaks already and are skipped.
            chunks = [c if any(k == 'br' for k, _ in c) else _balance_unmarked(c)[0]
                      for c in chunks]
        depth = 0
        style = None            # the {E04x} opener currently in effect, or None
        # chunk_start tracks where the CURRENT chunk's own content starts in
        # `out` (set in the loop body below, per chunk), so the line-start
        # scan in the paren-close reservation never walks back into an
        # earlier chunk's or an earlier MESSAGE's already-shipped box -
        # neither a chunk transition nor a message's own last box necessarily
        # ends on a literal {0x0A} (most single-line boxes do not), so
        # scanning for one alone can cross into unrelated, already laid-out
        # text and measure several boxes concatenated as if they were "the
        # current line".
        for ci, chunk in enumerate(chunks):
            prefix_px = 0       # width this chunk's first line has already spent
            if ci:
                # Close the open span before the break and re-open it after, innermost
                # first. `style` is None whenever the span closed on its own earlier in
                # this chunk, so a term that ends just before the break re-opens nothing.
                # `already_closes` is also true when the chunk's OWN leading tokens are
                # going to print a real {E040}/{E042} first: merging {E106} runs can now
                # put a real page break just before a closer the source already carries,
                # and emitting our own synthetic closer there doubles it up (a {E040}
                # with nothing between it and the source's own, in a box that never had
                # anything coloured in it - box N+1 cannot inherit style either way, so
                # skipping our closer here changes nothing rendered).
                already_closes = _opens_with_close(chunk)
                reopen = style if style is not None and not already_closes else None
                if style is not None and not already_closes: out.append(STYLE_OFF)
                if depth > 0:
                    # This synthetic ')' is appended straight to `out` after
                    # _layout() has already committed the chunk's lines, so
                    # the wrap decision above never budgeted for it - a line
                    # landing in the last few px of LINE_PX can ship one glyph
                    # over (traced 2026-09-27, spt 100/32: laid out at 236px,
                    # ')' is 5px in the MAIN table, 236+5=241). Reserve its
                    # width against the line already on `out`: if it does not
                    # fit, push that line's own last word onto a new line
                    # first, exactly as the ordinary wrap would have if it had
                    # known this glyph was coming.
                    ls = _cur_line_start(out, chunk_start)
                    if _line_width(out[ls:]) + W(chr(PAREN_CLOSE)) > LINE_PX:
                        # Moving the word down adds a line to THIS chunk. Only
                        # do that if the chunk still fits BOX_LINES afterward -
                        # otherwise the new line is a 4th one the box never
                        # shows, silently dropping text, which is worse than
                        # shipping this one line a few px over (found
                        # 2026-09-27 review: reserving the width inside
                        # _layout()/split_tokens() so pagination itself sees it
                        # would be the general fix, but that touches every
                        # parenthesised message's own box count and needs its
                        # own verification pass).
                        lines_here = 1 + _count_line_breaks(out, chunk_start)
                        if lines_here < BOX_LINES:
                            sp = None
                            for k in range(len(out) - 1, ls, -1):
                                if out[k] == SPACE:
                                    sp = k; break
                            if sp is not None:
                                out[sp] = 0x0A
                    out.append(PAREN_CLOSE)
                if term == AUTO_BREAK:
                    out.extend((0xE108, AUTO_DELAY, AUTO_BREAK, 0xE107, NEW_BOX_ARG))
                else:
                    out.extend((WAIT_BREAK, 0xE107, NEW_BOX_ARG))
                # chunk_start marks the NEXT chunk's own content, so it must
                # be taken AFTER the box-break sequence above but BEFORE the
                # paren re-open just below - missing that let a later
                # single-line box inside the same parenthetical be measured
                # without the reopened '(' it will actually carry, undercounting
                # that line's real width by one glyph.
                chunk_start = len(out)
                if depth > 0:
                    out.append(PAREN_OPEN)
                    prefix_px = W(chr(PAREN_OPEN))
                if reopen is not None: out.append(reopen)
                style = reopen
            else:
                chunk_start = len(out)
            placed, _ = _layout(chunk, prefix_px)
            cur = 0
            centred = False     # this row opened with {E20D}
            after_br = False
            for kind, val, ln, sp in placed:
                while ln > cur:
                    cur += 1; out.append(0x0A)
                    if centred and not after_br:
                        out.append(LAYOUT_ROW)      # a wrap inside a centred row
                    else:
                        centred = False
                after_br = kind == 'br'
                if kind == 'c' and val[0] == LAYOUT_ROW:
                    centred = True
                if kind == 'c':
                    out.extend(val)
                    for c in val:
                        if c in STYLE_ON: style = c
                        elif c in STYLE_CLOSERS: style = None
                elif kind == 'n':
                    out.append(0)
                elif kind == 'w':
                    if sp: out.append(SPACE)
                    out.extend(val)
                    for c in val:
                        if c == PAREN_OPEN: depth += 1
                        elif c == PAREN_CLOSE: depth = max(0, depth - 1)

    # Split the stream into messages; a message ends at a box-terminating code.
    scream_nl = _scream_newlines(units)
    hyphen_nl = _hyphen_newlines(units)
    i, n = 0, len(units)
    buf = []
    while i < n:
        v = units[i]
        if CTRL(v):
            tok = [OFFICIAL_TO_DS.get(v, v)]; i += 1
            for _ in range(ARGS.get(v, DEFAULT_ARGS)):
                if i < n and not CTRL(units[i]):
                    tok.append(units[i]); i += 1
            # BOX-OPEN PASSTHROUGH. Capcom's own {E107} argument is emitted
            # unchanged, and where that argument is 2 it means "continue inline in
            # the box already on screen" while Capcom means it to OPEN A FRESH
            # box. The DS then writes a whole new message into a box that was
            # never cleared, the line overflows, and the renderer chops it at the
            # box's right edge IN THE MIDDLE OF A WORD, losing everything after
            # the cut with nothing on screen to say so.
            #
            # Seen on the rig 2026-09-21 in the shipped release, entry 59 str0,
            # Episode 2: the second sentence ran on from the first one's question
            # mark on the same line and was cut off mid-word at the box edge, two
            # words simply gone. A tester independently
            # reported the same fault class in entry 80. Proof in
            # a photograph taken on the rig.
            #
            # The rule is narrow on purpose. It fires only where this {E107} is
            # OPENING a box, meaning no text has been laid into the current box
            # yet - the first one in a string, or one straight after a
            # box-terminating code. Only the value 2 is rewritten, and only to 3.
            # The values 1, 4, 7 and 9 that the fan script also uses are left
            # alone because nobody has established what they mean. Boxes this
            # converter creates itself already emit NEW_BOX_ARG, so they are
            # unaffected.
            if (BOX_OPEN_FIX and v == 0xE107 and len(tok) > 1 and tok[1] == 2
                    and not any(k == 'w' for k, _ in buf)):
                tok[1] = NEW_BOX_ARG
                _STATS['boxopen'] += 1
            if v in RESET and (v != 0xE106 or e106_clears(units, i)):
                # look ahead: is this a waiting or an auto-advancing terminator?
                # {E106} only takes this branch (a real box end) when
                # e106_clears() finds a prompt/popup code before the next
                # visible text unit - i is already just past {E106}'s args, so
                # this is exactly the position the helper expects. Every other
                # {E106} falls through to the buffering `else` below.
                emit(buf, v if v in (WAIT_BREAK, AUTO_BREAK) else WAIT_BREAK)
                out.extend(tok); buf = []; dq_open = False
            elif (v == LAYOUT_ROW and hard_nl == 'e20d'
                    and any(k == 'w' for k, _ in buf)
                    and buf[-1][0] != 'br'):
                # A {E20D} card row starting a NEW box-run, mid-buffer, after
                # real dialogue - only possible now that {E106} no longer
                # flushes, so a location/date card can arrive glued onto the
                # end of the prose that precedes it. A card has always
                # shipped in its own box and is photographed rendering
                # correctly that way (photographed on the rig); nothing establishes the
                # engine draws one correctly glued to preceding text, so give
                # it its own box on purpose rather than let it fall wherever
                # pagination happens to land.
                #
                # TWO GUARDS, not one, because a date/place card can hold
                # SEVERAL {E20D} rows of its own (a date row and two place
                # rows) and only the first may
                # open a box - `any(w in buf)` alone fires on every later row
                # too, since the earlier rows' own words are still sitting in
                # buf, and that splits a card that must stay in one box. A
                # source row-to-row separator is a REAL newline immediately
                # followed by {E20D} (hard_nl='e20d' above turns exactly that
                # into a 'br' token, never anything else does), so `buf[-1]`
                # being 'br' means this {E20D} is a later row of a card
                # already under way, not a fresh dialogue-to-card boundary -
                # leave it with what came before.
                #
                # AND THE WHOLE BRANCH IS GATED ON hard_nl == 'e20d', because
                # that is the ONLY mode that produces a 'br' token at all. The
                # four callers that pass hard_nl=False (inject.py:625,
                # loc_patch.py:192, desc_fit.py:34, desc_overflow.py:46) turn a
                # source newline into an 's' token instead, so the card-row
                # guard above would be permanently OFF for them and every later
                # card row would open a box - exactly the card-splitting fault
                # this guard exists to prevent. It fires 0 times from those
                # callers today, so the gate costs no byte, but a latent trap
                # that is already known to have been tripped once does not get
                # left armed.
                #
                # Measured across the corpus: of the 297 {E20D} that reach this
                # tokenizer, 217 are first-in-run with no word content yet
                # (unaffected), 79 are later card rows and EVERY ONE has 'br'
                # as its predecessor, and exactly 1 fires - the Gourd Lake card
                # this branch exists for. Cards split: 0.
                card_opened = _card_box_open_after_text(buf)
                emit(buf, WAIT_BREAK)
                # The card already has its own box opener ({E101 FFFF}) in what was just
                # flushed, so no break of ours follows it: that {E102} was an empty box
                # that waits for A (issue 6, entry 4 string 4, Gourd Lake). The prose is
                # laid out exactly as before.
                if not card_opened:
                    out.extend((WAIT_BREAK, 0xE107, NEW_BOX_ARG))
                buf = [('c', tok)]; dq_open = False
            else:
                # {E106} stays in RESET (other tools - audit_typography,
                # measure_linewidth, loc_patch - still need it as a box-end
                # code for their own purposes) but only e106_clears() decides
                # whether THIS occurrence flushes. An {E106} that does not
                # clear (no prompt/popup code before the next visible text
                # unit - the Fender case) lands here and must NOT flush a box:
                # it does not end one (see the comment on RESET above). Buffer
                # it like an ordinary control token, in its exact stream
                # position, so the text on both sides is laid out and
                # paginated as ONE box-run.
                buf.append(('c', tok))
            continue
        j = i
        while j < n and not CTRL(units[j]): j += 1
        run = units[i:j]; base = i; i = j
        cur = []
        for k, u in enumerate(run):
            if u == 0x0A:
                if cur: buf.append(('w', word_units(cur))); cur = []
                nxt = units[base + k + 1] if base + k + 1 < n else None
                if hard_nl is True or (hard_nl == 'e20d' and nxt == LAYOUT_ROW):
                    buf.append(('br', None))
                elif not buf or buf[-1][0] != 's':
                    # a newline inside a scream (or after a compound's hyphen) is still a
                    # space to the layout that decides the page breaks (so nothing around
                    # it moves); emit() then lays the boxes holding one out again without it
                    buf.append(('s', _SCREAM if base + k in scream_nl
                                else _HYPHEN if base + k in hyphen_nl else None))
            elif u in (0x20, 0x09):
                if cur: buf.append(('w', word_units(cur))); cur = []
                if not buf or buf[-1][0] != 's': buf.append(('s', None))
            elif u == 0:
                if cur: buf.append(('w', word_units(cur))); cur = []
                buf.append(('n', None))
            else:
                cur.append(u)
        if cur: buf.append(('w', word_units(cur)))
    emit(buf, WAIT_BREAK)
    # Glyph swap after layout, so wrapping and page breaks are decided on the periods
    # exactly as before and only the code points change.
    i = 0
    while i < len(out):
        if out[i] == 0xFF0E:
            j = i
            while j < len(out) and out[j] == 0xFF0E: j += 1
            if j - i >= 3:
                for k in range(i, j): out[k] = ELLIPSIS_UNIT
            i = j
        else:
            i += 1
    # The {E20D} -> {E050 11} rewrite is NOT done here: tools/sentence_breaks.py keys a string
    # by a hash of this output, {E20D} included, so rewriting it here made that guard fall back.
    # inject.py applies fix_centre_offsets after the hash-guarded passes. A static {E050 n}
    # with n in BAD_CENTRE_OFFSETS (0 ends the text, 10 reads as a newline) is refused here
    # whatever the width model.
    bad = static_bad_offsets(out)
    if bad:
        n = out[bad[0] + 1]
        raise ValueError('static {E050 %d} at unit %d: the engine reads %d as %s' % (
            n, bad[0], n, 'a newline (row draws flush left)' if n == 10 else
            'the end of the text (box prints empty)' if n == 0 else 'a control unit'))
    return out, unmapped
