# -*- coding: utf-8 -*-
"""Redraw the choice/prompt strips of jpn/idlocal.bin with Capcom's English.

The ~300 option buttons the game shows on choice menus ("John Doe / Tabby
Lloyd / Neither of them", topic lists, deductions) are graphics: entries
364-532 (224x32) and 534-670 (144x32), each a sprite bundle (RECN+RNAN+RGCN,
one cell of 64x32 objects) drawn on the cream plate of palette bank 0 (fill
index 4, dark-brown text core 7, an anti-aliasing ramp through 8-15/1-3/6).
The fan patch lettered them by hand; select_strips.json maps every strip to
its Collection string id (derived from the retail Japanese strips, see the
project notes), and the English is read from the player's own Collection
dump at build time, like the script. Text is set in the Collection's UD
Kakugo M at 14px, condensed up to 12% before stepping down a size, and
snapped to the plate's own palette by luminance.

Two things about how the text is set were wrong until 2026-09-21, both
reported by a tester who said the buttons did not look like the fan game's:

WEIGHT. Every glyph used to be drawn twice a pixel apart, a faux bold,
commented "as the fan's weight". The fan's weight is LIGHTER than that;
side by side the doubled draw is plainly heavier. The doubling now happens
only below BOLD_BELOW, because at 10-13px the single-drawn face goes thin
and washed. Measured over all 297 lettered strips, dropping the bold at
full size also LIFTS five strips a size step, since the text gets narrower,
and leaves only 17 below 14px.

BASELINE OVERSHOOT. Type designers let round shapes dip below the baseline
and rise above the x-height so they do not look shrunken. At these sizes
that fraction rounds up to a WHOLE PIXEL: at 13px flat-bottomed n m i l h r
k x z T H N I E F L end their solid ink on row 13 while round o e a c s d b
O C G S and the curved-footed u t end on row 14, so the line reads as
letters jumbled up and down. The fan's hand-drawn face has no overshoot and
sits dead level. The string is therefore set glyph by glyph on whole-pixel
pens, with each glyph's ink box resampled onto the rows the font's own
reference glyphs occupy. Measured over all 297: runs whose solid-ink bottom
is off the baseline 864 -> 41, no strip worse, and the set widths come out
byte-identical to the old whole-string draw, so kerning is preserved.

Ruled out by measurement and not worth re-investigating: the horizontal
condense is not the cause (the split is identical before and after it) and
neither is the rasteriser (a whole-string draw, getmask 'L' and getmask '1'
all split the same way; the OTF is PostScript-outlined with effectively no
hinting for FreeType to apply). An earlier attempt TRANSLATED the low glyphs
up instead of resampling them; that levelled the feet and lifted the heads,
because a round glyph overshoots at both ends. An attempt after that took
the target rows from the spread of the string being set, and one strip whose
text was mostly short letters but ended in a period skewed the split so far
that the ascender t was squashed by two rows. Hence the references come from
the FONT.

WEIGHT, AGAIN (2026-10-31). The double draw under 14px was still on, so the 17
strips too long for 14px at the 0.88 condense floor stepped down and came out
plainly bold next to their neighbours ("What really happened" beside "During
the contest"; a Discord tester pointed at it). The user chose: floor 0.80 and
no double draw anywhere (BOLD_BELOW = 0). 13 of the 17 now fit at 14px single
drawn, 4 (495 557 578 647) still step down and are single drawn too.
"""
import sys, os, io, json, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lz11 import decompress, compress
from nitro import ncgr, tile_pixels
from ncer import ncer
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, 'select_strips.json')
FONT = os.path.join('dump', 'title', 'fonts', 'FOT-UDKAKUGO_SMALLPR6-M.otf')

FILL, CORE = 4, 7
ROWS = range(2, 24)                 # plate interior
MARGIN = 4                          # px kept clear at each end of the interior
SIZES = (14, 13, 12, 11, 10)
CONDENSE = 0.80                     # narrowest allowed before stepping down
PALETTE_ENTRY = {'long': 363, 'short': 533}
PEN = 6                             # left pad every glyph is drawn at
BOLD_BELOW = 0                      # double-draw only under this size (0 = never)
DESCENDERS = set('gjpqy')
SNAP_TOL = 1                        # how far from a reference a glyph may snap
_REFS = {}                          # (fontfile, px, bold) -> (tops, base, desc)


# ---- container ----------------------------------------------------------
class Idlocal(object):
    def __init__(self, data):
        self.D = data
        self.n = struct.unpack_from('<I', data, 0)[0] // 8
        self.ents = [struct.unpack_from('<II', data, k * 8) for k in range(self.n)]

    def blob(self, i):
        o, s = self.ents[i]
        nxt = min([e[0] for e in self.ents if e[0] > o] + [len(self.D)])
        b = self.D[o:nxt]
        return decompress(b) if b[:1] == b'\x11' and (s & 0x80000000) else b

    def palette(self, i):
        b = self.blob(i)
        o = b.find(b'RLCN'); q = b.find(b'TTLP', o)
        plen = struct.unpack_from('<I', b, q + 16)[0]
        off = struct.unpack_from('<I', b, q + 20)[0]
        base = q + 8 + off
        cols = [struct.unpack_from('<H', b, base + 2 * k)[0] for k in range(plen // 2)]
        return [((c & 31) * 8, ((c >> 5) & 31) * 8, ((c >> 10) & 31) * 8) for c in cols]


def _parts(b):
    o = struct.unpack_from('<3I', b, 0)
    cells, mapping = ncer(b[o[0]:])
    data, bpp, cnt, _, _ = ncgr(b[o[2]:])
    boundary = 1 << (mapping & 3) if (mapping & 3) else 1
    return cells[0], data, bpp, cnt, boundary, o[2]


def grid(b):
    """Sprite bundle -> index grid (rows x cols) via the cell layout."""
    objs, data, bpp, cnt, boundary, _ = _parts(b)
    x0 = min(q['x'] for q in objs); y0 = min(q['y'] for q in objs)
    x1 = max(q['x'] + q['w'] for q in objs); y1 = max(q['y'] + q['h'] for q in objs)
    g = [[0] * (x1 - x0) for _ in range(y1 - y0)]
    for q in reversed(objs):
        tw, th = q['w'] // 8, q['h'] // 8
        for ty in range(th):
            for tx in range(tw):
                ti = q['tile'] * boundary + ty * tw + tx
                tp = tile_pixels(data, ti, bpp)
                for yy in range(8):
                    for xx in range(8):
                        c = tp[yy][xx]
                        if c:
                            g[q['y'] - y0 + ty * 8 + yy][q['x'] - x0 + tx * 8 + xx] = c
    return g


def encode(b, g):
    """Write index grid g back into bundle b's RGCN tiles (inverse of grid)."""
    objs, data, bpp, cnt, boundary, goff = _parts(b)
    if not bpp == 4:
        raise ValueError('expected 4bpp, got %r' % (bpp,))
    out = bytearray(b)
    pos = bytes(b).find(data, goff)
    if not pos > 0:
        raise ValueError('tile data not found in bundle')
    x0 = min(q['x'] for q in objs); y0 = min(q['y'] for q in objs)
    for q in objs:
        tw, th = q['w'] // 8, q['h'] // 8
        for ty in range(th):
            for tx in range(tw):
                ti = q['tile'] * boundary + ty * tw + tx
                for yy in range(8):
                    for xx in range(0, 8, 2):
                        Y = q['y'] - y0 + ty * 8 + yy
                        X = q['x'] - x0 + tx * 8 + xx
                        lo = g[Y][X]; hi = g[Y][X + 1]
                        out[pos + ti * 32 + yy * 4 + xx // 2] = (hi << 4) | lo
    return bytes(out)


# ---- lettering ----------------------------------------------------------
def _lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _run(f, s, px, bold):
    """One draw of `s` at the standard pen, doubled a pixel across when bold."""
    im = Image.new('L', (int(f.getlength(s)) + px * 2 + 12, px + 16), 0)
    d = ImageDraw.Draw(im)
    d.text((PEN, 4), s, font=f, fill=255)
    if bold:
        d.text((PEN + 1, 4), s, font=f, fill=255)
    return im


def _ink(im, th=128):
    """(x0, y0, x1, y1) of the SOLID ink, or None. The threshold matters: the
    anti-aliased fringe is a third of the drawn pixels and including it would
    put every glyph's box a row out."""
    p = im.load()
    rs = [y for y in range(im.height) for x in range(im.width) if p[x, y] >= th]
    if not rs:
        return None
    xs = [x for x in range(im.width) for y in range(im.height) if p[x, y] >= th]
    return min(xs), min(rs), max(xs), max(rs)


def _refs(fontfile, px, bold):
    """Reference rows off the font itself: (tops, baseline, descender bottom).

    x gives the x-height and the baseline, H the cap height, h the ascender,
    p the descender. Taking these from the FONT rather than from the string
    being set is what keeps one strip's letters from being sized by which
    other letters happen to share the strip."""
    key = (fontfile, px, bold)
    if key in _REFS:
        return _REFS[key]
    f = ImageFont.truetype(fontfile, px, layout_engine=ImageFont.Layout.BASIC)
    box = {}
    for ch in 'xHhp':
        b = _ink(_run(f, ch, px, bold))
        if b:
            box[ch] = b
    tops = sorted({box[c][1] for c in 'xHh' if c in box})
    base = box['x'][3] if 'x' in box else (box['H'][3] if 'H' in box else None)
    desc = box['p'][3] if 'p' in box else None
    _REFS[key] = (tops, base, desc)
    return _REFS[key]


def _snap(v, cands):
    if v is None:
        return None
    c = [k for k in cands if k is not None]
    if not c:
        return None
    n = min(c, key=lambda k: abs(k - v))
    return n if abs(n - v) <= SNAP_TOL else None


def text_image(text, px, fontfile):
    """Set `text` glyph by glyph with the baseline overshoot suppressed.

    Top and bottom are decided independently and only when the glyph is
    already within SNAP_TOL of a reference row, so a mark that never touches
    the baseline - apostrophe, quote, hyphen, full stop - keeps the box the
    font gave it. Glyph pens come from the cumulative advance of the whole
    string, which is what preserves kerning."""
    bold = px < BOLD_BELOW
    f = ImageFont.truetype(fontfile, px, layout_engine=ImageFont.Layout.BASIC)
    tops, base, desc = _refs(fontfile, px, bold)
    W = int(f.getlength(text)) + 2 * PEN + 6
    H = px + 16
    out = Image.new('L', (W, H), 0)
    po = out.load()
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        g = _run(f, ch, px, bold)
        b = _ink(g)
        piece, oy = g, 0
        if b is not None:
            t1, b1 = b[1], b[3]
            t0 = _snap(t1, tops)
            b0 = _snap(b1, [desc] if ch in DESCENDERS else [base])
            t0 = t1 if t0 is None else t0
            b0 = b1 if b0 is None else b0
            if (t0, b0) != (t1, b1) and b0 > t0:
                strip = g.crop((0, t1, g.width, b1 + 1))
                want = b0 - t0 + 1
                if strip.height != want:
                    strip = strip.resize((strip.width, want), Image.LANCZOS)
                piece, oy = strip, t0
        dx = int(round(f.getlength(text[:i])))
        pg = piece.load()
        for gy in range(piece.height):
            ty = gy + oy
            if not (0 <= ty < H):
                continue
            for gx in range(piece.width):
                v = pg[gx, gy]
                if v:
                    tx = gx + dx
                    if 0 <= tx < W and v > po[tx, ty]:
                        po[tx, ty] = v
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def fit(text, limit, fontfile):
    """-> (image, px, scale): largest size that fits, condensing up to CONDENSE."""
    for px in SIZES:
        im = text_image(text, px, fontfile)
        if im.width <= limit:
            return im, px, 1.0
        if im.width * CONDENSE <= limit:
            return im.resize((limit, im.height), Image.LANCZOS), px, limit / im.width
    im = text_image(text, SIZES[-1], fontfile)
    return im.resize((limit, im.height), Image.LANCZOS), SIZES[-1], limit / im.width


def letter(g, text, pal, fontfile):
    """Clear the plate interior of g and set `text` on it. Returns (px, scale)."""
    W = len(g[0])
    for y in ROWS:
        for x in range(3, W - 3):
            g[y][x] = FILL
    limit = W - 6 - 2 * MARGIN
    im, px, sc = fit(text, limit, fontfile)
    if im.height > len(ROWS) - 2:
        im = im.resize((im.width, len(ROWS) - 2), Image.LANCZOS)
    ramp = sorted([k for k in range(1, 16) if k != FILL], key=lambda k: _lum(pal[k]))
    lf, lc = _lum(pal[FILL]), _lum(pal[CORE])
    x0 = (W - im.width) // 2
    y0 = ROWS[0] + (len(ROWS) - im.height) // 2
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            a = p[x, y] / 255.0
            if a < 0.1:
                continue
            t = lf * (1 - a) + lc * a
            g[y0 + y][x0 + x] = min(ramp, key=lambda k: abs(_lum(pal[k]) - t))
    return px, sc


# ---- driver -------------------------------------------------------------
def load_map():
    return json.load(io.open(MAP, encoding='utf-8'))['strips']


def curly(s):
    """ASCII double quotes -> the face's curly pair, alternating open/close.
    UD Kakugo draws the ASCII quote as a small raised tick, which read as a
    stray mark on the four option strips that carry quotes (1.8.0)."""
    out, open_ = [], True
    for ch in s:
        if ch == '"':
            out.append('“' if open_ else '”'); open_ = not open_
        else:
            out.append(ch)
    return ''.join(out)


def english(loc_en):
    out = {}
    for key in ('gk2_select_long_en', 'gk2_select_short_en'):
        for sid, s in loc_en[key]:
            out[sid] = curly(s)
    return out


def replacements(idlocal_bytes, loc_en, fontfile=FONT, log=None):
    """-> ({entry: new bundle bytes}, stats). Untouched: empties and rows
    whose English is missing from the player's Collection."""
    import re
    idl = Idlocal(idlocal_bytes)
    en = english(loc_en)
    pal = {k: idl.palette(v)[:16] for k, v in PALETTE_ENTRY.items()}
    out, stats = {}, dict(drawn=0, skipped=0, condensed=0, stepped=0)
    for key, row in load_map().items():
        i = int(key)
        if row.get('empty'):
            continue
        sid = row.get('twin') or row['id']
        text = en.get(sid)
        if not text:
            stats['skipped'] += 1
            continue
        text = re.sub(r'<[^>]*>', '', text).strip()
        b = idl.blob(i)
        g = grid(b)
        px, sc = letter(g, text, pal[row['block']], fontfile)
        if sc < 1.0: stats['condensed'] += 1
        if px < SIZES[0]: stats['stepped'] += 1
        out[i] = encode(b, g)
        stats['drawn'] += 1
        if log and (px < SIZES[0] or sc < 0.95):
            log('  strip %d: %dpx x%.2f  %s' % (i, px, sc, text))
    return out, stats


def preview(idlocal_bytes, loc_en, outdir, fontfile=FONT, per=14):
    """Write review sheets of every redrawn strip in true colour."""
    idl = Idlocal(idlocal_bytes)
    repl, stats = replacements(idlocal_bytes, loc_en, fontfile)
    pal = {k: idl.palette(v)[:16] for k, v in PALETTE_ENTRY.items()}
    os.makedirs(outdir, exist_ok=True)
    items = sorted(repl.items())
    rows_map = load_map()
    n = 0
    for s in range(0, len(items), per):
        tiles = []
        for i, b in items[s:s + per]:
            g = grid(b); P = pal[rows_map[str(i)]['block']]
            im = Image.new('RGB', (len(g[0]), len(g)), (40, 40, 40)); px = im.load()
            for y in range(len(g)):
                for x in range(len(g[0])):
                    if g[y][x]: px[x, y] = P[g[y][x]]
            tiles.append((i, im))
        W = max(t.width for _, t in tiles) + 48; H = sum(t.height + 4 for _, t in tiles) + 4
        sheet = Image.new('RGB', (W, H), (20, 20, 20)); d = ImageDraw.Draw(sheet); y = 2
        for i, t in tiles:
            d.text((2, y + 10), str(i), fill=(255, 120, 120)); sheet.paste(t, (44, y)); y += t.height + 4
        sheet.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(outdir, 'strips_%02d.png' % n)); n += 1
    return stats, n


def rebuild(idlocal_bytes, repl, lz=(), pack=None):
    """New idlocal container with `repl` entries replaced (stored as
    literal-only LZ11, as plates.py does); every other entry keeps its bytes.
    Entries named in `lz` are stored as a real LZ11 stream (lz11.compress)
    instead: only the Mind Chess banner, whose literal-only form would need a
    45 KB temporary buffer on top of its 40 KB destination. `pack` gives another LZ11 compressor for an entry of
    `lz` ({entry: function})."""
    idl = Idlocal(idlocal_bytes)
    n, ents = idl.n, idl.ents
    order = sorted(range(n), key=lambda i: ents[i][0])
    ext = {}
    for k, i in enumerate(order):
        ext[i] = (ents[i][0], ents[order[k + 1]][0] if k + 1 < n else len(idlocal_bytes))
    table = bytearray(n * 8)
    body = bytearray()
    for i in range(n):
        o, s = ents[i]
        comp = s & 0x80000000
        stored = idlocal_bytes[ext[i][0]:ext[i][1]]
        size = s & 0x7FFFFFFF
        if i in repl:
            raw = repl[i]
            if i in lz:
                stored = (pack or {}).get(i, compress)(raw)
            else:
                out = bytearray(b'\x11' + len(raw).to_bytes(3, 'little'))
                for p in range(0, len(raw), 8):
                    out.append(0); out += raw[p:p + 8]
                stored = bytes(out)
            size = len(raw); comp = 0x80000000
        while (n * 8 + len(body)) % 4:
            body += b'\x00'
        struct.pack_into('<II', table, i * 8, n * 8 + len(body), size | comp)
        body += stored
    return bytes(table) + bytes(body)


def rom_file(rom, path):
    """Bytes of `path` inside a ROM image (FAT lookup via inject.file_id)."""
    from inject import file_id
    fid = file_id(rom, path)
    fat = struct.unpack_from('<I', rom, 0x48)[0]
    a, b = struct.unpack_from('<II', rom, fat + fid * 8)
    return bytes(rom[a:b])


def apply_to_rom(rom, loc_en, fontfile=FONT, log=None):
    """Redraw the strips inside a ROM image; returns (rom, stats)."""
    import title_logo
    cur = rom_file(rom, 'jpn/idlocal.bin')
    repl, stats = replacements(cur, loc_en, fontfile, log)
    return title_logo.splice(rom, 'jpn/idlocal.bin', rebuild(cur, repl)), stats


def selftest(idlocal_bytes):
    """encode(grid(b)) must reproduce b byte for byte on untouched strips."""
    idl = Idlocal(idlocal_bytes)
    for i in (364, 400, 532, 534, 600, 670):
        b = idl.blob(i)
        if not encode(b, grid(b)) == b:
            raise RuntimeError('round trip failed on %d' % i)
    return True


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    data = open('dump/ds_fan/jpn/idlocal.bin', 'rb').read()
    print('round trip:', selftest(data))
    loc = json.load(io.open('dump/loc_en.json', encoding='utf-8'))
    stats, n = preview(data, loc, sys.argv[1] if len(sys.argv) > 1 else 'out/strip_preview')
    print(stats, n, 'sheets')
