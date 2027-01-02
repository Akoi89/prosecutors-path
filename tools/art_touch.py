"""Finished re-letterings laid over the pictures the earlier steps draw (runs last of the picture steps).

art_touch.npz holds only what changes: for each picture the sha256 of the pixels it expects to find, the positions that
change and their new palette indices; and the sha256 of the palettes those pictures are drawn with.
  jpn/upcut_local.bin    134, 136, 138, 140-199 and 96  "Your 3 PM Cakestravaganza" on the cake show's sign
                         200  the three small lines of the Viewing Platform ticket
                         216  the Breaking News headline, with PAL_SLOTS of its palette entry 217 (no other picture uses it)
  jpn/opening_local.bin  13   the same line on the cake show's card
The sign and card are set in Capcom's Mode Mina Large B at 8 px; the headline (9.1 px) and ticket (7.8 px) in Capcom's UD
Kakugo M, whose W, V and A stay open at that size. No letter is scaled after it is drawn. A picture that is not the expected one stops the
build (--any-rom: the step is left out).
"""
import hashlib
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'art_touch.npz')
UPCUT, OPENING = 'jpn/upcut_local.bin', 'jpn/opening_local.bin'
NEWS, NEWS_PAL = 216, 217
ENTRIES = (96, 134, 136, 138) + tuple(range(140, 201)) + (NEWS,)
KEYS = tuple('u%03d' % e for e in ENTRIES) + ('card',)


class ArtTouchError(Exception):
    pass


def sha(grid):
    return hashlib.sha256(np.asarray(grid, np.uint8).tobytes()).hexdigest()


def load(path=None):
    """The data file, whole: every picture of KEYS with a change for each position, and nothing else."""
    with np.load(path or DATA, allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    want = {p + k for k in KEYS for p in ('sha_', 'pos_', 'idx_')}
    want |= {'sha_pal', 'sha_upals', 'sha_cardpal', 'pal_slots', 'pal_rgb'}
    if set(data) != want:
        raise ArtTouchError('art_touch.npz: missing or unknown parts %r' % sorted(set(data) ^ want)[:4])
    for k in KEYS:
        p, i = data['pos_' + k], data['idx_' + k]
        if p.ndim != 1 or p.shape != i.shape or not len(p) or len(np.unique(p)) != len(p):
            raise ArtTouchError('art_touch.npz: picture %s is damaged' % k)
    if data['pal_slots'].ndim != 1 or data['pal_rgb'].shape != (len(data['pal_slots']), 3) or not len(data['pal_slots']):
        raise ArtTouchError('art_touch.npz: the palette is damaged')
    return data


def upcut_palettes_sha(upcut):
    """One sha256 over the palettes of every picture in ENTRIES, the news headline's own (sha_pal) aside."""
    import choice_strips as cs
    from cg_art import palette_of
    from item_pics import _content
    from txtcut import table
    idl, ents = cs.Idlocal(upcut), table(upcut)
    h = hashlib.sha256()
    for p in sorted({palette_of(ents, e) for e in ENTRIES if e != NEWS}):
        h.update(b'%d:' % p + _content(idl, p))
    return h.hexdigest()


def _put(grid, data, key):
    if sha(grid) != str(data['sha_' + key]):
        raise ArtTouchError('picture %s is not the one the new lettering was made for' % key)
    out = np.array(grid)
    out.reshape(-1)[data['pos_' + key]] = data['idx_' + key]
    return out


def patch_upcut(upcut, data):
    """-> (new container, {entry: (pixels changed, stored bytes)})"""
    import choice_strips as cs
    from cg_art import write_pal
    from item_pics import _content, _extents_of, pic_grid, pic_write
    from nitro import nclr
    idl = cs.Idlocal(upcut)
    repl, res = {}, {}
    if upcut_palettes_sha(upcut) != str(data['sha_upals']):
        raise ArtTouchError('the palettes of the re-lettered pictures are not the ones they were made with')
    for e in ENTRIES:
        key = 'u%03d' % e
        gfx = _content(idl, e)
        repl[e] = pic_write(gfx, _put(pic_grid(gfx), data, key))
        res[e] = len(data['pos_' + key])
    palb = _content(idl, NEWS_PAL)
    pal = [tuple(c) for c in nclr(palb)]
    if hashlib.sha256(palb).hexdigest() != str(data['sha_pal']):
        raise ArtTouchError('palette %d is not the one the news headline was made for' % NEWS_PAL)
    for s, c in zip(data['pal_slots'].tolist(), data['pal_rgb'].tolist()):
        pal[s] = tuple(c)
    newpal = write_pal(palb, pal)
    lz, src = tuple(sorted(repl)), upcut
    if idl.ents[NEWS_PAL][1] & 0x80000000:
        repl[NEWS_PAL] = newpal
        lz += (NEWS_PAL,)
    else:                                          # stored plain, same length: written where it lies
        o = idl.ents[NEWS_PAL][0]
        src = upcut[:o] + newpal + upcut[o + len(newpal):]
    want = dict(repl)
    want[NEWS_PAL] = newpal
    out = cs.rebuild(src, repl, lz=lz)
    back, ext = cs.Idlocal(out), _extents_of(out)
    for i in range(idl.n):
        if _content(back, i) != (want[i] if i in want else _content(idl, i)):
            raise ArtTouchError('%s entry %d does not read back as meant' % (UPCUT, i))
    return out, {e: (n, ext[e][1] - ext[e][0]) for e, n in res.items()}


def patch_opening(container, data):
    """-> (new container, pixels changed)"""
    import opening_card as oc
    from ncer import ncer
    if hashlib.sha256(oc.entry(container, oc.E_PAL)[0]).hexdigest() != str(data['sha_cardpal']):
        raise ArtTouchError('the card\'s palette is not the one its lettering was made with')
    cells, mapping = ncer(oc.entry(container, oc.E_CELLS)[0])
    gfx = oc.entry(container, oc.E_GFX)[0]
    doff, tiles = oc.gfx_split(gfx)
    canvas = oc.cell_canvas(cells[0], tiles, mapping, oc.CARD_ORIGIN, (oc.CARD_W, oc.CARD_H))
    new = _put(np.where(canvas < 0, 0, canvas), data, 'card')
    if (canvas.reshape(-1)[data['pos_card']] < 0).any():
        raise ArtTouchError('the card\'s lettering falls outside its sprites')
    tiles = bytearray(tiles)
    oc.write_cell(tiles, cells[0], mapping, oc.CARD_ORIGIN, new)
    g = bytearray(gfx)
    g[doff:doff + len(tiles)] = tiles
    out = oc.rebuild(container, {oc.E_GFX: bytes(g)}, lz=(oc.E_GFX,))
    if oc.entry(out, oc.E_GFX)[0] != bytes(g):
        raise ArtTouchError('%s entry %d does not round-trip' % (OPENING, oc.E_GFX))
    return out, len(data['pos_card'])


def apply_to_rom(rom, log=None, any_rom=False):
    import title_logo
    from choice_strips import rom_file
    log = log or (lambda s: None)
    try:
        data = load()
        up, res = patch_upcut(rom_file(rom, UPCUT), data)
        op, n = patch_opening(rom_file(rom, OPENING), data)
        new = title_logo.splice(title_logo.splice(rom, UPCUT, up), OPENING, op)
    except Exception as e:                        # a foreign ROM's containers can fail before the pixel check is reached
        if not any_rom:
            if isinstance(e, ArtTouchError):
                raise ArtTouchError('%s (pass --any-rom to build without the new lettering)' % e)
            raise
        log('new lettering: NOT applied, --any-rom given (%s: %s)' % (type(e).__name__, e))
        return rom, False
    log('new lettering: %d pictures of %s (%d to %d px each), the cake show\'s card (%d px)'
        % (len(res), UPCUT, min(v[0] for v in res.values()), max(v[0] for v in res.values()), n))
    return new, True
