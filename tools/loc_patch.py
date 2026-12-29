# -*- coding: utf-8 -*-
"""Patch DS entries from the Collection's Unity Localization string tables.

Evidence/profile descriptions, Logic cards and talk topics are NOT in the Collection's
SPT script files - they live in `localization-string-tables-<lang>_trial` (the "trial"
bundle actually carries the whole game's UI text). Match DS strings to the JAPANESE
table, then substitute the English from the same row id.
"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
from spt import all_strings, parse
from build_spt import build_ds
import dstext
import condense
import condense_rows

CTRL = lambda v: 0xE000 <= v <= 0xF8FF
from paths import work as _work
_D = _work('dump')
# DS-only tail the Collection dropped; the fan patch renders it as 'Touch the
# Check Button for details.' - which wraps to TWO of the description box's four
# lines at 180px and was pushing dozens of otherwise-fitting official
# descriptions over the limit. This shorter form keeps the instruction and the
# button's actual label on a single line. The wording is ours, not Capcom's.
SUFFIX_JA = '《詳細》で見られる。'
SUFFIX_EN = 'Touch Check for details.'

def _norm(s):
    return re.sub(r'\s+', '', s or '')

# A number of description and Logic card rows carry real Capcom English, but the
# DS Japanese differs from the Collection's loc table only by an added 、 (comma)
# here and there, or by the DS-only SUFFIX_JA tail above (which the Collection
# dropped entirely). Strip ONLY 、 and whitespace here - nothing else - so this
# stays a punctuation/suffix fix, not a fuzzy match that could pull in an
# unrelated wording.
def _norm_tolerant(s):
    return re.sub(r'[\s、]+', '', s or '')

class _Lookup(dict):
    """Exact-match dict (unchanged keys/values, same as before) plus a .tolerant
    dict on the side for the comma/suffix-tolerant second pass. Callers that only
    ever did `t in lookup` / `lookup[t]` (inject.py, desc_overflow.py) see no
    difference; patch_entry alone also reads .tolerant."""
    def __init__(self):
        super().__init__()
        self.tolerant = {}

def load_lookup():
    ja = json.load(open(os.path.join(_D, 'loc_ja.json'), encoding='utf-8'))
    en = json.load(open(os.path.join(_D, 'loc_en.json'), encoding='utf-8'))
    out = _Lookup()
    tol_src = {}   # tolerant key -> (exact key, English) of the row that claimed it
    for k in ja:
        ek = k[:-3] + '_en'
        if ek not in en:
            continue
        a = {i: t for i, t in ja[k]}
        b = {i: t for i, t in en[ek]}
        for i in a:
            if i in b and a[i] and b[i]:
                out.setdefault(_norm(a[i]), b[i])
                tk, xk = _norm_tolerant(a[i]), _norm(a[i])
                prev = tol_src.get(tk)
                if prev and prev[0] != xk and prev[1] != b[i]:
                    raise ValueError('loc_patch: two different Japanese rows collapse to one '
                                     'comma-tolerant key but have different English (%r / %r); '
                                     'the tolerant lookup would pick one silently' % (prev[0], xk))
                tol_src.setdefault(tk, (xk, b[i]))
                out.tolerant.setdefault(tk, b[i])
    return out

def _ds_plain(u):
    return re.sub(r'\s+', '', ''.join(chr(v) for v in u if (not CTRL(v) and v > 0x20) or v == 0x0A))

# Fan location terms harmonised to Capcom's in rows that KEEP fan text, so a
# description can't call a room one thing while the official dialogue beside it
# calls it another (the updated Rubber Glove said "workroom A" where every
# official line says "workshop"). Substitution only - same letter count, and
# 'workshop' measures 2px narrower, so wrapping cannot change. Applied solely
# to the description/Logic banks this module patches; full fan scenes elsewhere
# keep their own vocabulary untouched.
def _fw_units(s):
    return [0x3000 if c == ' ' else ord(c) - 0x21 + 0xFF01 for c in s]

FAN_TERMS = [(_fw_units('workroom'), _fw_units('workshop')),
             (_fw_units('Workroom'), _fw_units('Workshop'))]

def _fix_fan_terms(u):
    u = list(u)
    for find, repl in FAN_TERMS:
        k = 0
        while k <= len(u) - len(find):
            if u[k:k+len(find)] == find:
                u[k:k+len(find)] = repl
                k += len(repl)
            else:
                k += 1
    return u

def _to_units(s):
    return [ord(c) for c in s]

# The description box is not the dialogue box: it holds 4 lines (189 of the fan's
# strings use 4) and is wider - the fan's widest line measures 224px in dstext's model
# and nothing exceeds it. So wrap wider and never insert page breaks here.
# Every box in this game has its own geometry - measure the fan patch's own strings
# for that box rather than assuming the dialogue box's numbers.
#   (px, lines) taken as the fan's widest shipped line and its max line count.
# Measure the fan's own lines for THAT box, and EXCLUDE the padded 'Age: NN  Gender'
# header - its wide spacing inflates the maximum and made an earlier pass pick 224px,
# which clipped every description at the right edge.
#   detailMsg (excl. header): p95 179, p99 184, max 197
#   logicKW:                  p95 175, p99 181, max 185
# The evidence/profile description card draws a SMALLER font than the dialogue box, and
# dstext._w (the dialogue model) does not describe it: a budget of 180 dialogue-units let
# lines run past the card's edge and the game clipped their last glyph in v1.4.x-1.5.2
# (two description lines each lost their final letter this way).
# The card was therefore measured in game (2026-09-02): the text field is 140 DS px wide
# (window x 259..617 in a 687x1064 capture, 2.5625 px per DS px) and every line whose
# ink reached that column was cut, so the field is the hard limit. Per-glyph advances of
# the card's font were fitted from rendered lines and live in tools/desc_font.json; the
# fitter wraps with those advances and a margin below the field width. Glyphs never seen
# in the measured lines (kept outside this repo) get a deliberately generous advance, so
# an unmeasured letter can only wrap early, never clip.
# The Logic card draws the same face in a narrower panel beside its picture. It kept the
# old dialogue-unit budget (176) until a tester's capture of 1.10.0 (2026-09-26) showed a
# card line running onto the panel's frame: that line measures 141.8 with desc_font, the
# one above it 127.2 fits, and the panel's inside ends near 134 in the same units (ink
# runs about 2 px under the advance sum). LOGIC_PX leaves a 2 px gap. A card that needs a
# fourth line at this width keeps the fan's wording, as descriptions already do.
LOGIC_PX = 132
BOXES = {
    'detailMsg': (None, 4),     # width comes from DESC_FONT below (real DS px)
    'logicKW':   ('logic', 3),  # Logic cards: desc_font advances, LOGIC_PX wide
}
_DESC_FONT = None
def desc_font():
    """(width_fn, line_px) for the description card, loaded from tools/desc_font.json."""
    global _DESC_FONT
    if _DESC_FONT is None:
        import json as _json, os as _os
        d = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'desc_font.json'), encoding='utf-8'))
        adv = {k: float(v) for k, v in d['advances'].items()}
        fb = d['fallback']           # {'space','narrow','wide','upper','lower','digit','other'}
        narrow, wide = set(d['narrow']), set(d['wide'])
        def w(ch):
            o = ord(ch)
            if o == 0xFF3F: ch = ' '
            elif 0xFF01 <= o <= 0xFF5E: ch = chr(o - 0xFF01 + 0x21)
            elif o == 0x201D or o == 0x2019: ch = "'"
            elif o == 0x2025: ch = '.'
            if ch in adv: return adv[ch]
            if ch == ' ': return fb['space']
            if ch in narrow: return fb['narrow']
            if ch in wide: return fb['wide']
            if ch.isupper(): return fb['upper']
            if ch.isdigit(): return fb['digit']
            if ch.islower(): return fb['lower']
            if ord(ch) >= 0x2E80: return fb['cjk']
            return fb['other']
        _DESC_FONT = (w, float(d['line_px']))
    return _DESC_FONT

DESC_PX = 224
DESC_LINES = 4

def box_width(px):
    """(width_fn, line_px) for a BOXES width entry: None is the description card,
    'logic' the Logic card, a number an estimate-units budget."""
    if px is None:
        return desc_font()
    if px == 'logic':
        return desc_font()[0], LOGIC_PX
    return dstext._estimate, px

def _fan_age_line(u):
    """The fan patch prepends an 'Age: NN  Gender: X' line that the Japanese lacks;
    keep it, since the Collection stores those fields separately."""
    out = []
    for v in u:
        if v == 0x0A: break
        out.append(v)
    s = ''.join(chr(v - 0xFF01 + 0x21) if 0xFF01 <= v <= 0xFF5E else ' ' for v in out)
    return out if s.startswith('Age') else None

# Profiles whose header gives an age the game should not: (bank, string) -> (the field as
# the fan wrote it, Capcom's field for that profile, from gk2_item_name_en). The dead
# read "Deceased" there (Japanese 故人), and "???" reads "Age: ??" (Japanese ？？？).
AGE_FIELDS = {
    (432, 290): ('Age: dead', 'Deceased'),
    (432, 304): ('Age: 17', 'Age: ??'),
    (432, 332): ('Age: dead', 'Deceased'),
    (432, 334): ('Age: dead', 'Deceased'),
}

def _age_field(line, old, new):
    """The fan's header line with its age field replaced, padded so that 'Gender' stays
    in the same column. Stops the build when the line does not start with `old`."""
    # 0xFF3F is the game's space, and sits inside the full-width letters' range
    s = ''.join(' ' if v == 0xFF3F else chr(v - 0xFEE0) if 0xFF01 <= v <= 0xFF5E else ' ' for v in line)
    if not s.startswith(old + ' '):
        raise SystemExit('AGE_FIELDS: the header does not start with %r: %r' % (old, s))
    rest = s[len(old):]
    spaces = len(rest) - len(rest.lstrip(' '))
    width = desc_font()[0]
    units = lambda t: [0xFF3F if c == ' ' else ord(c) + 0xFEE0 for c in t]
    px = lambda t: sum(width(chr(v)) for v in units(t))
    n = max(1, int(round((px(old) + spaces * px(' ') - px(new)) / px(' '))))
    return units(new) + [0xFF3F] * n + list(line[len(old) + spaces:])

def patch_entry(ds_entry, jp_src, lookup, box='detailMsg', bank=None):
    """Substitute official English into a DS entry, aligned by the JP source file.
    Returns (bytes, replaced_count, condensed_stats) - condensed_stats is
    (applied, fallback) for tools/condense_rows.py's rows in this bank, (0, 0)
    when bank is None or has none."""
    D = list(all_strings(ds_entry, True))
    J = list(all_strings(open(jp_src, 'rb').read(), False))
    listed = {k for b, k in AGE_FIELDS if b == bank}
    if len(D) != len(J):
        if listed:
            raise SystemExit('AGE_FIELDS: bank %d has %d strings, its Japanese source %d' % (bank, len(D), len(J)))
        return ds_entry, 0, (0, 0)
    h = parse(ds_entry, True)[0]
    recs, n = [], 0
    condensed_applied = condensed_fallback = 0
    tolerant = getattr(lookup, 'tolerant', None)
    suf_ws = _norm(SUFFIX_JA)
    suf_tol = _norm_tolerant(SUFFIX_JA)
    for k, (_, a, _, u) in enumerate(D):
        t = _ds_plain(J[k][3])
        eng = suffix = None
        # Exact match first (unchanged): DS text against the loc table's JA text,
        # whitespace differences only.
        if t and t in lookup:
            eng = lookup[t]
        elif t.endswith(suf_ws) and t[:-len(suf_ws)] in lookup:
            eng = lookup[t[:-len(suf_ws)]]; suffix = SUFFIX_EN
        # Tolerant second: only when the exact key misses, also strip 、 (comma)
        # differences before comparing - see _norm_tolerant above.
        elif tolerant:
            tt = _norm_tolerant(t)
            if tt and tt in tolerant:
                eng = tolerant[tt]
            elif tt.endswith(suf_tol) and tt[:-len(suf_tol)] in tolerant:
                eng = tolerant[tt[:-len(suf_tol)]]; suffix = SUFFIX_EN
        if eng is None:
            fu = _fix_fan_terms(u)
            if fu != list(u): n += 1
            recs.append((a, fu)); continue
        # a few official descriptions are condensed to fit the box - only rows
        # whose fan wording contradicts official dialogue; see tools/condense.py
        c = condense.apply(t, eng)
        if c is not None:
            eng = c
        head = []
        for v in u:
            if CTRL(v) or v < 0x20: head.append(v)
            else: break
        age = _fan_age_line(u[len(head):])
        if k in listed and age:
            age = _age_field(age, *AGE_FIELDS[bank, k])
        px, maxln = BOXES.get(box, (DESC_PX, DESC_LINES))

        def _wrap(text):
            """(conv units, fits) for one candidate body text in this row's
            box - header/suffix/line-count gate all applied, called on
            Capcom's own text first and, only if that fails, again on
            tools/condense_rows.py's approved text (see below)."""
            old = dstext.LINE_PX
            old_fn = dstext.WIDTH_FN
            old_accent = dstext.ACCENT_SLOTS_ON
            if px is None or px == 'logic':  # measured widget font (description, Logic cards)
                dstext.WIDTH_FN, line_px = box_width(px)
            else:
                # This widget's budget in BOXES was cut in the ESTIMATE's units. Once the
                # dialogue font switched to real advances, measuring this box with them
                # against that budget shrank it by 12-14% and pushed strings back to fan
                # text: 2,163 char units of Menus & UI coverage, lost silently because
                # the overall total went up at the same time. Keep the model its budget
                # was cut for.
                dstext.WIDTH_FN = dstext._estimate
                line_px = px
            dstext.LINE_PX = line_px
            # This card's font is smaller than the dialogue face and whether its slots
            # carry the same redrawn accents has not been checked (dstext.ACCENT_SLOTS);
            # keep the plain letter here rather than assume they do.
            dstext.ACCENT_SLOTS_ON = False
            try:
                # These tables are wrapped for the Collection's own card (~35 chars),
                # so their newlines are soft too - fold them and re-wrap for this box.
                # The suffix is ours, and does get a line of its own.
                conv, _ = dstext.convert(_to_units(text), page=False, hard_nl=False)
                if suffix:
                    sc, _ = dstext.convert(_to_units(suffix), page=False, hard_nl=False)
                    conv = conv + [0x0A] + sc
            finally:
                dstext.LINE_PX = old
                dstext.WIDTH_FN = old_fn
                dstext.ACCENT_SLOTS_ON = old_accent
            if age: conv = age + [0x0A] + conv
            return conv, 1 + sum(1 for v in conv if v == 0x0A) <= maxln

        # Try Capcom's own wording through the gate first. tools/condense_rows.py
        # only substitutes its approved text - same header/suffix logic, fewer
        # words in the body - when Capcom's row fails THIS gate, and only when
        # its own source hash still matches what the row was built against; the
        # substitute is then run through the SAME gate again. This way a future
        # budget increase that lets Capcom's own line fit ships that line, not a
        # condensed one still sitting in the table unused.
        conv, fits = _wrap(eng)
        if not fits:
            cr_text = condense_rows.loc_text(bank, k) if bank is not None else None
            if cr_text is not None:
                if condense_rows.loc_source_ok(bank, k, eng):
                    cconv, cfits = _wrap(cr_text)
                    if cfits:
                        conv, fits = cconv, True
                        condensed_applied += 1
                    else:
                        condensed_fallback += 1
                else:
                    condensed_fallback += 1
        if not fits:
            # Official wording overruns the box; the fan's fits. Keep the fan's.
            fu = _fix_fan_terms(u)
            if fu != list(u): n += 1
            recs.append((a, fu)); continue
        tail = [v for v in u if CTRL(v) and v in dstext.RESET][-1:]
        recs.append((a, head + conv + tail))
        n += 1
        if age:
            listed.discard(k)
    if listed:
        raise SystemExit('AGE_FIELDS: bank %d, listed string(s) not patched as expected: %s'
                         % (bank, ', '.join(map(str, sorted(listed)))))
    if not n:
        return ds_entry, 0, (condensed_applied, condensed_fallback)
    return (build_ds(recs[0][1], recs[1:], h['term'], h['scale'], h['last']), n,
            (condensed_applied, condensed_fallback))
