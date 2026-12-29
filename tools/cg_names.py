# -*- coding: utf-8 -*-
"""Re-letter the fan character names drawn into three close-up graphics.

jpn/upcut_local.bin entries 210 and 242 are log tables and entry 100 is a room
map; the fan patch drew its own character names into the artwork, and Capcom's
Collection has no text rows for these pictures. So the names are swapped in
place: the old name's pixels are erased to the ground colour and the official
name is rendered with the fan's own face (tools/txtcut_font.json), in the same
colour, at the same origin.

The tables are dark text on white cells (letter spacing as on the text
screens). The map labels are dark glyphs with a 1 px orthogonal halo, set one
pixel tighter than the screens, centred on their room.

Runs AFTER txtcut.py on the same container:
    python tools/cg_names.py IN_upcut_local.bin OUTDIR [--rom in.nds out.nds]
"""
import sys, os, struct, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nitro import ncgr, nclr, _sections
from title_text import repack
from txtcut import table, load_font, blit, glyph_adv, write_gfx, W, H
from PIL import Image

# entry -> list of edits. Each edit: the box whose old ink is erased (any pixel
# not the ground colour inside it becomes ground), the new text, its left x or
# centre x, its baseline, the ink colour, and the style.
MAP_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'map_font.json')
INK100, HALO100, TAN100 = (82, 82, 82), (247, 239, 231), (189, 165, 140)
HALO100B = (222, 214, 198)   # the halo's diagonal corners, a softer tone
HALL100, LIFT100, OUT100 = (189, 181, 173), (165, 156, 140), (107, 107, 107)      # the grounds of the fountain hall, the lift and the outside

WHITE, CYAN = (255, 255, 255), (165, 214, 231)
INK_LOG = (74, 74, 74)
# the table's cell rows between its horizontal lines, and the one row of the cell the picture's bottom edge cuts off
_ROWS = [(y + 1, y + 19) for y in range(30, 190, 20)] + [(191, 191)]
# fill rectangles (x0, y0, x1, y1, colour), applied before the words: the old "April 4" underline goes, the one under the new
# "April 4" is drawn at the right, and the column line at x 136 moves to 156
LOG_OPS = ([(8, 23, 104, 23, WHITE), (160, 23, 247, 23, CYAN)]
           + [(136, a, 136, b, WHITE) for a, b in _ROWS] + [(156, a, 156, b, CYAN) for a, b in _ROWS])
LOG_HEAD = [{'box': (9, 31, 246, 49), 'text': '', 'x': 9, 'base': 44, 'ink': INK_LOG},                       # the old column heads go
            {'box': (9, 5, 105, 22), 'text': 'Keycard Log', 'x': 14, 'base': 19, 'ink': INK_LOG},
            {'box': (170, 5, 246, 22), 'text': 'April 4', 'cx': 203, 'base': 19, 'ink': INK_LOG},
            {'box': (10, 32, 71, 48), 'text': 'User ID', 'cx': 40, 'base': 44, 'ink': INK_LOG},
            {'box': (75, 32, 154, 48), 'text': 'Time of Use', 'cx': 115, 'base': 44, 'ink': INK_LOG, 'spacing': -1},
            {'box': (158, 32, 245, 48), 'text': 'User Name', 'cx': 201, 'base': 44, 'ink': INK_LOG}]

EDITS = {
    # the contest map: Capcom's own English map (Collection cut02_003_eng) labels
    # the rooms Gusto's / Scone's / Tangaroa's / Frost's; the second line "Room"
    # stays as the fan drew it. Only the label's ink and halo are erased, since
    # the wedge outlines share the dark colour. The same picture letters the fan's
    # Fountain Patio / EV / Gardens as Fountain Hall / Elevator / Garden; the lift is
    # EL here ("Elevator" is wider than its room), as on the plain plan of the hall
    # (upcut_local 102, tools/plan_labels.py). Each of these three names its own ground,
    # and the outside's halo corners take the lighter grey the fan gave them there.
    100: {'ground': TAN100, 'erase': [INK100, HALO100, HALO100B], 'face': 'map',
          'edits': [{'box': (40, 42, 98, 56), 'text': "Gusto's", 'cx': 68, 'base': 52, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B},
                    {'box': (161, 42, 206, 56), 'text': "Scone's", 'cx': 183, 'base': 52, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B},
                    {'box': (19, 88, 68, 101), 'text': "Tangaroa's", 'cx': 43, 'base': 98, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B},
                    {'box': (191, 88, 235, 101), 'text': "Frost's", 'cx': 212, 'base': 98, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B},
                    {'box': (112, 87, 144, 97), 'text': 'Hall', 'x': 120, 'base': 95, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B, 'ground': HALL100},
                    {'box': (119, 46, 136, 56), 'text': 'EL', 'x': 122, 'base': 54, 'spacing': -1, 'ink': INK100, 'halo': HALO100, 'halo2': HALO100B, 'ground': LIFT100},
                    {'box': (106, 177, 149, 187), 'text': 'Garden', 'x': 111, 'base': 185, 'ink': INK100, 'halo': HALO100, 'halo2': HALL100, 'ground': OUT100}]},
    # the keycard log, laid out as Capcom's (Collection cut03_026_eng): the heading "Keycard Log" at the left, "April 4" over
    # an underline at the right, the column heads "User ID / Time of Use / User Name" and the rows "Gavelle (with the grave accent), Verity" and
    # "Ringer, Rosie". The words are set in the same face the tool used for the names. "Time of Use" and "Gavelle (with the grave accent), Verity"
    # are wider than the fan's columns, so the column line between the time and name columns moves from x 136 to 156 and
    # the two long words are set one pixel tighter per letter. Each name stands on the baseline of its row's figures (64 and 84).
    210: {'ground': (255, 255, 255), 'keep': [(165, 214, 231)], 'ops': LOG_OPS,
          'edits': LOG_HEAD + [{'box': (139, 73, 246, 89), 'text': 'Ringer, Rosie', 'x': 160, 'base': 84, 'ink': (74, 74, 74), 'spacing': -1}]},
    242: {'ground': (255, 255, 255), 'keep': [(165, 214, 231)], 'ops': LOG_OPS,
          'edits': LOG_HEAD + [{'box': (139, 53, 246, 70), 'text': 'Gav\u00e8lle, Verity', 'x': 160, 'base': 64, 'ink': (74, 74, 74), 'spacing': -1},
                               {'box': (139, 73, 246, 89), 'text': 'Ringer, Rosie', 'x': 160, 'base': 84, 'ink': (74, 74, 74), 'spacing': -1}]},
}


def grave_e(font):
    """An e with a grave accent (the face has none), built from the face's own e: two rows of a diagonal stroke, a blank row,
    then the e. The glyph is three rows taller than the e and has the same advance."""
    e = dict(font['e'])
    width = len(e['bits'][0])
    acc = ['0' * 2 + '10' + '0' * (width - 4), '0' * 2 + '01' + '0' * (width - 4)]
    e['bits'] = acc + ['0' * width] + list(e['bits'])
    e['h'] = e['h'] + 3
    return e


def palette_index(pal, rgb):
    for i, c in enumerate(pal):
        if c == rgb:
            return i
    raise KeyError('colour %s not in palette' % (rgb,))


FAN_SHA256 = {      # the fan's pictures and palettes (decoded) the boxes above were measured on
    100: 'ea09b7b7e1c1e14c3dc4fad1750972476083853ee2848342c20baaafa63355bf',
    101: '9ac0fa0f51c937e9c11afc73057eace532035c5d37a2dcc7d0b6dc72b5c40785',
    210: 'bb2e9454290a2e020422de2442e115ff2de45f23afd71af4742bbe15ce2a8b29',
    211: '13cf240dbab2e6e287caf16908f3c8d934ff9b5f26436896993260498d2fadb5',
    242: 'd7eaa94b4cda895f73ce96ac906b38f850fcc18c39adca0a39252cb3ab48038c',
    243: '13cf240dbab2e6e287caf16908f3c8d934ff9b5f26436896993260498d2fadb5',
}


class CgNamesError(ValueError):
    pass


def image_of(gfx, pal):
    data, bpp, cnt, tw, th = ncgr(gfx)
    im = Image.new('P', (W, H))
    px = im.load()
    for t in range(cnt):
        bx, by = (t % tw) * 8, (t // tw) * 8
        blk = data[t * 64:(t + 1) * 64]
        for y in range(8):
            for x in range(8):
                px[bx + x, by + y] = blk[y * 8 + x]
    return im


def draw_text(px, font, space, text, x, base, ink, spacing=0, halo=None, halo2=None):
    """Render text at pen x / baseline; spacing adjusts every advance. halo is
    the index of a 1 px outline drawn first: orthogonal neighbours in halo,
    diagonal-only corners in halo2 (the fan's softer corner tone)."""
    if halo is not None:
        tmp = Image.new('P', (W, H), 0)
        tp = tmp.load()
        pen = x
        for c in text:
            if c == ' ':
                pen += space + spacing; continue
            blit(tp, font, c, pen, base, 1)
            pen += glyph_adv(font, c, space) + spacing
        for yy in range(H):
            for xx in range(W):
                if tp[xx, yy]:
                    continue
                orth = any(0 <= xx + dx < W and 0 <= yy + dy < H and tp[xx + dx, yy + dy]
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                diag = any(0 <= xx + dx < W and 0 <= yy + dy < H and tp[xx + dx, yy + dy]
                           for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)))
                if orth:
                    px[xx, yy] = halo
                elif diag and halo2 is not None:
                    px[xx, yy] = halo2
    pen = x
    for c in text:
        if c == ' ':
            pen += space + spacing; continue
        blit(px, font, c, pen, base, ink)
        pen += glyph_adv(font, c, space) + spacing
    return pen


def text_width(font, space, text, spacing=0):
    return sum(glyph_adv(font, c, space) + spacing for c in text) - 2 - spacing


def apply_entry(gfx, pal, spec, faces, log, entry):
    font, space = faces[spec.get('face', 'text')]
    im = image_of(gfx, pal)
    px = im.load()
    ground = palette_index(pal, spec['ground'])
    keep = {palette_index(pal, c) for c in spec.get('keep', [])}
    erase = {palette_index(pal, c) for c in spec.get('erase', [])}
    for (x0, y0, x1, y1, rgb) in spec.get('ops', []):
        idx = palette_index(pal, rgb)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px[x, y] = idx
    for ed in spec['edits']:
        x0, y0, x1, y1 = ed['box']
        # a box that names its own ground holds nothing but the old name and its outline: all of it goes
        under = palette_index(pal, ed['ground']) if ed.get('ground') else ground
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                v = px[x, y]
                if (v in erase) if erase and not ed.get('ground') else (v != under and v not in keep):
                    px[x, y] = under
        ink = palette_index(pal, ed['ink'])
        halo = palette_index(pal, ed['halo']) if ed.get('halo') else None
        halo2 = palette_index(pal, ed['halo2']) if ed.get('halo2') else None
        spacing = ed.get('spacing', 0)
        w = text_width(font, space, ed['text'], spacing)
        x = ed['x'] if 'x' in ed else ed['cx'] - w // 2
        draw_text(px, font, space, ed['text'], x, ed['base'], ink, spacing, halo, halo2)
        log.append('entry %d: %r at x=%d base=%d, %d px wide' % (entry, ed['text'], x, ed['base'], w))
    return write_gfx(gfx, im)


def make_faces():
    mf = json.load(open(MAP_FONT, encoding='utf-8'))
    tf, tsp = load_font()
    tf = dict(tf)
    tf['\u00e8'] = grave_e(tf)                      # the face has no accented e: its e under a grave accent
    return {'text': (tf, tsp), 'map': (mf['font'], mf['space'])}


def build(src, outdir, any_rom=False):
    """-> (path of the new container, {entry: graphics}, log lines). A picture that is not the fan's stops the build, because the
    boxes are erased without looking at what is in them; with any_rom it is left as it is and the log says so."""
    faces = make_faces()
    data = open(src, 'rb').read()
    E = table(data)
    repl, log = {}, []
    os.makedirs(outdir, exist_ok=True)
    for entry, spec in sorted(EDITS.items()):
        gfx, palb = E[entry], E[entry + 1]
        if not (gfx[:4] == b'RGCN' and palb[:4] == b'RLCN'):
            raise ValueError('entry %s: unexpected container types' % (entry,))
        if any(hashlib.sha256(E[k]).hexdigest() != FAN_SHA256[k] for k in (entry, entry + 1)):
            why = "upcut_local entry %d is not the fan's picture" % entry
            if not any_rom:
                raise CgNamesError('%s (build.py --any-rom builds without its new names)' % why)
            log.append('entry %d: NOT re-lettered, --any-rom given (%s)' % (entry, why))
            continue
        pal = nclr(palb)
        repl[entry] = apply_entry(gfx, pal, spec, faces, log, entry)
        im = image_of(repl[entry], pal)
        flat = [c for rgb in pal for c in rgb]
        im.putpalette(flat + [0] * (768 - len(flat)))
        im.convert('RGB').resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(outdir, 'cg_names_%03d_preview3x.png' % entry))
    new = repack(data, repl)
    out = os.path.join(outdir, 'upcut_local.bin')
    open(out, 'wb').write(new)
    return out, repl, log


if __name__ == '__main__':
    src, outdir = sys.argv[1], sys.argv[2]
    out, repl, log = build(src, outdir)
    print('\n'.join(log))
    print('graphics re-lettered: %d' % len(repl))
    if '--rom' in sys.argv:
        from title_logo import splice
        i = sys.argv.index('--rom')
        rom = splice(open(sys.argv[i + 1], 'rb').read(), 'jpn/upcut_local.bin', open(out, 'rb').read())
        open(sys.argv[i + 2], 'wb').write(rom)
        print('wrote', sys.argv[i + 2])
