# -*- coding: utf-8 -*-
"""Negative tests for bufcheck. Run from the port folder:
    python tools/test_bufcheck.py <built rom> [dump folder]

Reads the three built files out of the ROM, shows the unmodified blobs pass,
then feeds each of checks a to q, s and t (there is no r) a mutated copy (in memory only) and requires a
BufCheckError. Prints the message of each. Raises if any mutation is accepted
or the clean blobs are refused.
"""
import concurrent.futures
import os
import struct
import subprocess
import tempfile
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bufcheck
import lz11
from bufcheck import BufCheckError
from build_spt import build_ds, build_archive
from spt import all_strings, parse, tails as spt_tails


def replace_row(ent, row, fn):
    """Rebuild an SPT entry with row `row` replaced by fn(units)."""
    h = parse(ent, True)[0]
    S = list(all_strings(ent, True))
    rows = [list(t[3]) for t in S]
    ncnt = len(rows)
    rows[row] = fn(rows[row])
    marks = [struct.unpack_from('<I', ent, 0x10 + 8 * r)[0] for r in range(ncnt)]
    tl = spt_tails(ent, True)
    keep = [t if t != [0] else None for t in tl]
    recs = [(S[i][1], rows[i]) for i in range(1, ncnt)]
    return build_ds(rows[0], recs, marks[-1], h['scale'], 0, keep)


def swap_entry(spt, i, new):
    ents = bufcheck.spt_entries(spt)
    ents[i] = new
    return build_archive(ents)


def pad_slot(container, e, n):
    """The container with n zero bytes added to the end of entry e's slot (later offsets moved), the stream untouched."""
    t = bufcheck._table(container)
    end = bufcheck._extents(t, len(container))[e][1]
    out = bytearray(container[:end] + bytes(n) + container[end:])
    for i, (off, size) in enumerate(t):
        if off >= end:
            struct.pack_into('<I', out, i * 8, off + n)
    return bytes(out)


def must_raise_for(name, fn, what):
    """Like must_raise, and the message has to name `what` (the entry that is wrong)."""
    try:
        fn()
    except BufCheckError as e:
        if what not in str(e) or 'over its bound' not in str(e):
            raise SystemExit('FAILED: %s raised for another reason or entry: %s' % (name, e))
        print('  RAISED  %-52s %s' % (name, str(e)[:110]))
        return
    raise SystemExit('FAILED: %s was accepted' % name)


def must_raise(name, fn, expect):
    """fn must raise BufCheckError whose message contains `expect` (so a test meant for one check cannot pass because
    another check fired first)."""
    try:
        fn()
    except BufCheckError as e:
        if expect not in str(e):
            raise SystemExit('FAILED: %s raised for another reason (wanted %r): %s' % (name, expect, e))
        print('  RAISED  %-46s %s' % (name, e))
        return
    raise SystemExit('FAILED: %s was accepted' % name)


def declare_plus(stream, k):
    """the LZ11 stream with its declared decoded size raised by k (the data left as it is)."""
    st = bytearray(stream)
    size = int.from_bytes(st[1:4], 'little')
    if size == 0:
        raise SystemExit('test setup: extended LZ11 size header not handled')
    st[1:4] = (size + k).to_bytes(3, 'little')
    return bytes(st)


def cut_with(cd, blob):
    """cutdata.bin with slot 47 replaced by `blob` (literal-only stream, appended)."""
    t = bufcheck._table(cd)
    n = len(t)
    table = bytearray(cd[:n * 8])
    body = bytearray(cd[n * 8:])
    off = n * 8 + len(body)
    body += lz11.compress(blob)
    while len(body) % 4:
        body += b'\x00'
    struct.pack_into('<II', table, bufcheck.CUT_SLOT * 8, off, 0x80000000 | len(blob))
    struct.pack_into('<II', table, (n - 1) * 8, n * 8 + len(body), 0)
    return bytes(table) + bytes(body)


def slot(container, t, e):
    """(start, end) of a live entry: it ends where the next live one begins (empty slots may point anywhere)."""
    a = t[e][0]
    return a, min([o for o, s in t if s & 0x7FFFFFFF and o > a] + [len(container)])


def set_entry(container, e, dec):
    """The container with entry e holding `dec` (a literal-only stream where the table says LZ11), later slots moved."""
    t = bufcheck._table(container)
    a, b = slot(container, t, e)
    size = t[e][1]
    st = dec
    if size & 0x80000000:
        st = bytes([0x11]) + len(dec).to_bytes(3, 'little') + b''.join(b'\0' + dec[k:k + 8] for k in range(0, len(dec), 8))
    st += bytes(-len(st) % 4)
    out = bytearray(container[:a] + st + container[b:])
    for i, (off, s) in enumerate(t):
        struct.pack_into('<II', out, i * 8, off + len(st) - (b - a) if off >= b else off, s)
    return bytes(out)


def get_entry(container, e):
    t = bufcheck._table(container)
    a, b = slot(container, t, e)
    size = t[e][1]
    return lz11.decompress(container[a:b]) if size & 0x80000000 else container[a:a + (size & 0x7FFFFFFF)]


def paint(dec, share=1.0, value=0x11):
    """The entry with the last `share` of its picture's pixel bytes set to one value."""
    p = dec.find(b'RAHC')
    size, off = struct.unpack_from('<II', dec, p + 24)
    n = int(size * share)
    end = p + 8 + off + size
    return dec[:end - n] + bytes([value]) * n + dec[end:]


def flip(data, at, value=None):
    out = bytearray(data)
    out[at] = out[at] ^ 0x55 if value is None else value
    return bytes(out)


def test_finished_rom(rom, dumpdir):
    """Checks u to y (the ones that compare with the fan's files), each on a mutated copy in memory."""
    def fan(path):
        with open(os.path.join(dumpdir, 'ds_fan', *path.split('/')), 'rb') as f:
            return f.read()

    built = {p: bufcheck.rom_file(rom, p) for p in bufcheck.SWEEP + ('jpn/spt.bin', 'com/cutdata.bin', 'com/kenji2_sound.sdat')}

    print('u. script file against the fan\'s')
    spt, fspt = built['jpn/spt.bin'], fan('jpn/spt.bin')
    bufcheck.check_spt_fan(spt, fspt)
    t = bufcheck._table(spt)
    must_raise('entry 342 altered', lambda: bufcheck.check_spt_fan(flip(spt, t[342][0] + t[342][1] - 6), fspt),
               expect="not the fan's bytes")
    must_raise('two slots on one entry', lambda: bufcheck.check_spt_fan(
        spt[:21 * 8] + spt[22 * 8:23 * 8] + spt[22 * 8:], fspt), expect='share their bytes')
    bad = bytearray(spt)
    struct.pack_into('<H', bad, t[76][0] + 16 + 8 * 4 + 4, 0xFFFF)
    must_raise('entry 76: a row offset of 0xFFFF', lambda: bufcheck.check_spt_fan(bytes(bad), fspt), expect='entry 76')

    print('v. description rows')
    ents = bufcheck.spt_entries(spt)
    hit = next((r for r, _a, _n, u in all_strings(ents[432], ds=True) if bufcheck.plain_units(u) > 80 and 0x0A in u), None)
    one_line = replace_row(ents[432], hit, lambda u: [0x78 if v == 0x0A else v for v in u])
    must_raise('entry 432: a description on one line', lambda: bufcheck.check_desc_rows({**ents, 432: one_line}),
               expect='description 432')

    print('w. cutdata')
    cd, fcd = built['com/cutdata.bin'], fan('com/cutdata.bin')
    bufcheck.check_cutdata_slots(cd, fcd)
    five = get_entry(cd, 10)
    must_raise('cutdata 10 declares 5 more records', lambda: bufcheck.check_cutdata_slots(
        set_entry(cd, 10, flip(five, 4, five[4] + 5)), fcd), expect='records')
    must_raise('cutdata 10 data changed', lambda: bufcheck.check_cutdata_slots(
        set_entry(cd, 10, flip(five, len(five) - 1)), fcd), expect="not the fan's data")
    must_raise('cutdata 10 pointing at 11', lambda: bufcheck.check_cutdata_slots(
        cd[:80] + cd[88:96] + cd[88:], fcd), expect='same place')

    print('x. picture containers')

    def sweep(name, e, dec):
        return lambda: bufcheck.check_sweep(name, set_entry(built[name], e, dec), fan(name))

    def now(name, e):
        return get_entry(built[name], e)

    for name in bufcheck.SWEEP:
        bufcheck.check_sweep(name, built[name], fan(name))
    d = now('jpn/logic_keyword_local.bin', 5)
    must_raise('logic card 5 header byte', sweep('jpn/logic_keyword_local.bin', 5, flip(d, d.find(b'RGCN') + 7)),
               expect='graphic header')
    for name, e in (('jpn/logic_keyword_local.bin', 60), ('jpn/title_local.bin', 0), ('jpn/opening_local.bin', 13),
                    ('jpn/upcut_local.bin', 8), ('jpn/opening_local.bin', 0)):
        if name == 'jpn/logic_keyword_local.bin' and get_entry(fan(name), e) == now(name, e):
            raise SystemExit('test setup: %s %d is the fan\'s' % (name, e))
        must_raise('%s %d painted one colour' % (name[4:-4], e), sweep(name, e, paint(now(name, e))), expect='is blank')
    must_raise('upcut_local 8 second half one colour', sweep('jpn/upcut_local.bin', 8, paint(now('jpn/upcut_local.bin', 8), 0.5)),
               expect='parts of the picture are one colour')
    tp = now('jpn/title_local.bin', 1)
    p = tp.find(b'TTLP')
    size, off = struct.unpack_from('<II', tp, p + 16)
    must_raise('palette title_local 1 one colour', sweep('jpn/title_local.bin', 1, tp[:p + 8 + off] + bytes([0x1F, 0]) * (size // 2)
                                                         + tp[p + 8 + off + size:]), expect='colours of the palette are the same')
    pal = now('jpn/upcut_local.bin', 9)
    p = pal.find(b'TTLP')
    size, off = struct.unpack_from('<II', pal, p + 16)
    at, half = p + 8 + off, size // 2
    for where, a in (('first', at), ('second', at + half)):
        must_raise('palette upcut_local 9, %s half black' % where,
                   sweep('jpn/upcut_local.bin', 9, pal[:a] + bytes(half) + pal[a + half:]), expect='is black')
    for name, e in (('jpn/idlocal.bin', 20), ('jpn/upcut_local.bin', 12)):
        must_raise('%s %d (not redrawn) quarter painted' % (name[4:-4], e), sweep(name, e, paint(get_entry(fan(name), e), 0.25)),
                   expect='no step redraws it')
    f = fan('jpn/upcut_local.bin')
    cut = set_entry(built['jpn/upcut_local.bin'], 8, now('jpn/upcut_local.bin', 8))
    q = bufcheck._table(cut)
    bad = bytearray(cut)
    struct.pack_into('<I', bad, 9 * 8, q[9][0] - 600)
    must_raise('upcut_local 8 cut 600 bytes short', lambda: bufcheck.check_sweep('jpn/upcut_local.bin', bytes(bad), f),
               expect='upcut_local.bin entry 8')
    font = bufcheck.rom_file(rom, 'com/font.bin')
    at = rom.find(font)
    must_raise('an untouched file altered', lambda: bufcheck.check_untouched(flip(rom, at + 64), dumpdir),
               expect="com/font.bin is not the fan's file")

    model = now('jpn/modelitemlocal.bin', 1)
    import bag_tex
    bag = bag_tex.parse(model)['textures']['bag_01']
    must_raise('modelitemlocal 1: texture bag_01 one value', sweep(
        'jpn/modelitemlocal.bin', 1, model[:bag['off']] + bytes([7]) * bag['size'] + model[bag['off'] + bag['size']:]),
        expect='texture bag_01 is blank')
    screen = now('jpn/title_local.bin', 2)
    p = screen.find(b'NRCS')
    size = struct.unpack_from('<I', screen, p + 16)[0]
    # the first two places stay, so the header comparison passes and the map rule is the one that has to see it
    must_raise('title_local 2: screen map of one tile', sweep(
        'jpn/title_local.bin', 2, screen[:p + 24] + struct.pack('<H', 1) * (size // 2 - 2) + screen[p + 20 + size:]),
        expect='screen map hold one tile')
    must_raise('idlocal 25 as the fan has it (no "Commence" halves)', lambda: bufcheck.check_commence(
        get_entry(fan('jpn/idlocal.bin'), 25)), expect='has no tiles')

    print('y. sound, banner and code')
    snd, fsnd = built['com/kenji2_sound.sdat'], fan('com/kenji2_sound.sdat')
    bufcheck.check_sound(snd, fsnd)
    fat = struct.unpack_from('<I', snd, 0x20)[0]
    files = [struct.unpack_from('<II', snd, fat + 12 + 16 * i) for i in range(struct.unpack_from('<I', snd, fat + 8)[0])]
    o, n = files[bufcheck.SOUND_CHANGED[0]]
    s = o + struct.unpack_from('<I', snd, o + 0x3C)[0]                       # its first sample
    end = o + n

    def sound(data):
        return lambda: bufcheck.check_sound(data, fsnd)

    must_raise('a silent sample', sound(snd[:s + 12] + bytes(end - s - 12) + snd[end:]), expect='silent?')
    must_raise('loop flag set', sound(flip(snd, s + 1, 1)), expect='loop flag')
    must_raise('sample rate 1 Hz', sound(snd[:s + 2] + b'\x01\x00' + snd[s + 4:]), expect='sample rate')
    must_raise('sample length + 1000', sound(snd[:s + 8] + struct.pack('<I', struct.unpack_from('<I', snd, s + 8)[0] + 1000)
                                             + snd[s + 12:]), expect='does not end')
    sq = next(o for o, _n in files if snd[o:o + 4] == b'SSEQ')
    must_raise('a sequence (SSEQ) altered', sound(flip(snd, sq + 0x1C)), expect='rewrites only')
    info = struct.unpack_from('<I', snd, 0x18)[0]
    must_raise('32 bytes of the INFO block', sound(snd[:info + 64] + bytes([0xAA]) * 32 + snd[info + 96:]), expect='INFO block')
    must_raise('no voice changed (the fan\'s own sound file)', sound(fsnd[:8] + struct.pack('<I', len(fsnd)) + fsnd[12:]),
               expect='0 files changed')
    b = struct.unpack_from('<I', rom, 0x68)[0]
    must_raise('banner icon byte', lambda: bufcheck.check_banner(flip(rom, b + 0x40)), expect='CRC')
    from banner import crc16
    for what, off, expect in (('icon', 0x40, 'icon'), ('title', 0x340, 'title')):
        block = bytearray(rom[b:b + 0x840])
        if off < 0x240:
            block[off] ^= 0x55
        else:
            block[off:off + 2] = bytes(2)
        struct.pack_into('<H', block, 2, crc16(bytes(block[0x20:0x840])))
        must_raise('banner %s changed, CRC redone' % what,
                   lambda block=bytes(block): bufcheck.check_banner(rom[:b] + block + rom[b + 0x840:]), expect=expect)
    block = bytearray(rom[b:b + 0x840])
    block[0x40] ^= 0x55
    struct.pack_into('<H', block, 2, crc16(bytes(block[0x20:0x840])))
    other = rom[:b] + bytes(block) + rom[b + 0x840:]
    bufcheck.check_banner(rom, rom)
    bufcheck.check_banner(other, other)          # a fan ROM with another icon: it is the one compared with
    must_raise('banner icon not the given fan ROM\'s', lambda: bufcheck.check_banner(rom, other), expect='icon')
    bufcheck.check_code(rom)
    arm9 = struct.unpack_from('<I', rom, 0x20)[0]
    must_raise('an arm9 byte', lambda: bufcheck.check_code(flip(rom, arm9 + 0x4000)), expect='code')
    table = struct.unpack_from('<I', rom, 0x50)[0]
    fid = struct.unpack_from('<I', rom, table + 24)[0]
    ov = struct.unpack_from('<I', rom, struct.unpack_from('<I', rom, 0x48)[0] + 8 * fid)[0]
    must_raise('an overlay byte', lambda: bufcheck.check_code(flip(rom, ov + 16)), expect='code')
    guard_cases(rom)


def _pack_arm9(job):
    import arm9_guard
    return arm9_guard.blz_encode(*job)[0]


def guard_cases(rom):
    """The picture decoder guard: the built arm9 against the fan's (made here by putting the original words back)."""
    import arm9_guard as g
    import check_packed
    off, size = g.read_arm9(rom)
    good = bytes(rom[off:off + size])
    image, raw, _h, _e = g.blz_decode(good)
    if bufcheck.unpack_in_place(good) != image:
        raise SystemExit('FAILED: the arm9 unpacks differently over its own bytes')
    patches = g.build_patch()
    if {p[0]: p[2] for p in patches} != bufcheck.GUARD_WORDS:
        raise SystemExit('FAILED: arm9_guard.py and bufcheck.GUARD_WORDS name different words')

    def job(changes):
        img = bytearray(image)
        for addr, word in changes:
            struct.pack_into('<I', img, g.img_off(addr), word)
        return bytes(img), raw, size
    first, last = patches[0], patches[-1]
    # packing takes about ten seconds a time: four at once
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        fan9, no_first, no_last, one_more = pool.map(_pack_arm9, [
            job([(p[0], p[1]) for p in patches]), job([(first[0], first[1])]), job([(last[0], last[1])]),
            job([(0x02000C00, 0x12345678)])])
    fan = bytearray(rom)
    fan[off:off + size] = fan9
    bufcheck.check_code(rom, bytes(fan))
    bufcheck.check_code(bytes(fan), bytes(fan), guarded=False)
    print('  PASSED  the guarded arm9 against the fan\'s, and the fan\'s own with --any-rom')
    must_raise('the guard missing', lambda: bufcheck.check_code(bytes(fan), bytes(fan)), expect='decoder guard')
    must_raise('the guard there but not reported', lambda: bufcheck.check_code(rom, bytes(fan), guarded=False), expect='code')
    for p, arm9 in ((first, no_first), (last, no_last)):
        must_raise('guard word %08X missing' % p[0], lambda arm9=arm9: bufcheck.check_guard(arm9, fan9), expect='decoder guard')
    must_raise('one more arm9 word changed', lambda: bufcheck.check_guard(one_more, fan9), expect='decoder guard')
    must_raise('an arm9 byte, against the fan ROM itself', lambda: bufcheck.check_code(flip(rom, off + 0x4000), bytes(fan)), expect='arm9')
    must_raise('the arm9 one byte shorter', lambda: bufcheck.check_guard(good[:-1], fan9), expect='another size')
    # every byte of the arm9 counts, and a damaged one gives a message and no traceback
    for at, what in ((size - 9, 'a filler byte'), (size - 12, 'the last packed byte'), (size - 5, 'the footer length'),
                     (size - 7, 'the packed length'), (size - 2, 'the unpacked length'), (raw + 1, 'the first packed byte')):
        for against in (bytes(fan), None):
            must_raise('%s of the arm9 damaged%s' % (what, '' if against else ', no fan ROM'),
                       lambda at=at, against=against: bufcheck.check_code(flip(rom, off + at), against), expect='arm9')
    for against in (bytes(fan), None):
        must_raise('a byte straight after the arm9', lambda against=against: bufcheck.check_code(flip(rom, off + size + 5), against), expect='expected code')
    for at in range(size - 13, size - 4000, -37):       # the bytes the console reads first
        try:
            bufcheck.unpack_in_place(flip(good, at))
        except bufcheck.BufCheckError:
            pass

    def refuses(what, blob, **kw):
        fd, path = tempfile.mkstemp(suffix='.nds')
        os.close(fd)
        try:
            with open(path, 'wb') as f:
                f.write(blob)
            try:
                g.apply_file(path, **kw)
                done = True
            except g.GuardError as e:
                done = False
                print('  raised  %s: %s' % (what, str(e)[:110]))
            with open(path, 'rb') as f:
                same = f.read() == blob
        finally:
            os.remove(path)
        if done and not kw:
            raise SystemExit('FAILED to raise: %s' % what)
        if not same:
            raise SystemExit('FAILED: %s, but the file was changed' % what)
    refuses('guarding a ROM that already has the guard', bytes(rom))
    refuses('the same with --any-rom', bytes(rom), any_rom=True)
    for at, what in ((size - 12, 'packed byte'), (size - 7, 'packed length')):
        refuses('a damaged %s' % what, flip(bytes(fan), off + at))
        refuses('a damaged %s with --any-rom' % what, flip(bytes(fan), off + at), any_rom=True)
    refuses('a ROM cut short', bytes(fan[:off + size]))
    at = struct.unpack_from('<I', fan, 0x40)[0]
    at += struct.unpack_from('<I', fan, at)[0]
    while not fan[at] & 0x80:                            # the first folder in the root
        at += 1 + fan[at]
    at += 1 + (fan[at] & 0x7F)
    refuses('a folder that holds the root folder', bytes(fan[:at]) + b'\x00\xf0' + bytes(fan[at + 2:]))
    for what, blob in (('an empty ROM', b''), ('a wild file table', rom[:0x48] + b'\xff' * 4 + rom[0x4C:]),
                       ('a wrong overlay table size', rom[:0x54] + b'\xff\xff\xff\x7f' + rom[0x58:])):
        for against in (bytes(fan), None):
            must_raise('%s%s' % (what, '' if against else ', no fan ROM'),
                       lambda blob=blob, against=against: bufcheck.check_code(blob, against), expect='cut short or its code')
    romdiff_cases(rom, bytes(fan), off, size)
    fa = check_packed._files(rom)['com/bustup.bin'][0]
    e0 = struct.unpack_from('<I', rom, fa)[0]
    refuses('a packed picture whose own size differs from the table', flip(bytes(fan), fa + e0 + 1))
    path = None
    try:
        fd, path = tempfile.mkstemp(suffix='.nds')
        with os.fdopen(fd, 'wb') as f:
            f.write(fan)
        g.apply_file(path)
        with open(path, 'rb') as f:
            if f.read() != rom:
                raise SystemExit('FAILED: guarding the fan\'s arm9 again does not give this ROM')
        print('  PASSED  guarding the fan\'s arm9 again gives this ROM')
    finally:
        os.remove(path)


def romdiff_cases(rom, fan, off, size):
    """audits/romdiff.py: exit 0 for the same code or the guard alone, 1 for any other arm9 byte, also between two guarded ROMs."""
    tool = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audits', 'romdiff.py')
    with tempfile.TemporaryDirectory() as d:
        def put(name, blob):
            path = os.path.join(d, name)
            with open(path, 'wb') as f:
                f.write(blob)
            return path
        old, good = put('fan9.nds', fan), put('good.nds', rom)
        for what, a, blob, want in (
                ('the guard alone', old, None, 0), ('the same ROM', good, None, 0),
                ('a byte after the arm9', good, flip(rom, off + size + 5), 1), ('a filler byte', good, flip(rom, off + size - 9), 1),
                ('a byte after the arm9, old ROM without the guard', old, flip(rom, off + size + 5), 1)):
            r = subprocess.run([sys.executable, tool, a, good if blob is None else put('bad.nds', blob)],
                               capture_output=True, text=True, errors='replace')
            if r.returncode != want or (want and 'BAD' not in r.stdout):
                raise SystemExit('FAILED: romdiff, %s: exit %d, expected %d\n%s%s' % (what, r.returncode, want, r.stdout[-600:], r.stderr[-600:]))
            print('  PASSED  romdiff, %s: exit %d' % (what, want))


def main(rom_path, dumpdir='dump'):
    rom = open(rom_path, 'rb').read()
    fan = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'idlocal.bin'), 'rb').read()
    spt, idl, cut = bufcheck.rom_files(rom)
    print(bufcheck.check_blobs(spt, idl, cut, fan))
    ents = bufcheck.spt_entries(spt)

    print('a. spt need')
    for what, new in (('emptied', b'\0\0\0\0'), ('emptied to nothing', b'')):
        d_ = dict(ents)
        d_[76] = new
        must_raise('script entry 76 %s' % what, lambda: bufcheck.check_spt_need(d_), expect='entry 76 is missing')
    d_ = dict(ents)
    del d_[76]
    must_raise('script entry 76 missing', lambda: bufcheck.check_spt_need(d_), expect='entry 76 is missing')
    e = bytearray(ents[5])
    h = struct.unpack_from('<H', e, 8)[0]
    struct.pack_into('<H', e, 8, 0x1000)                      # header hint of entry 5 -> 0x1000
    must_raise('entry 5 header longest %d -> 4096' % h, lambda: bufcheck.check_blobs(swap_entry(spt, 5, bytes(e)), idl, cut, fan), expect='over the 0x2000 script buffer')
    e = bytearray(ents[7])
    ncnt = struct.unpack_from('<H', e, 6)[0]
    struct.pack_into('<H', e, 0xC + 8 * (ncnt - 1) + 2, 0x0FFF)   # last row's length in the row table
    must_raise('entry 7 last row length -> 4095 (hint stays)', lambda: bufcheck.check_blobs(swap_entry(spt, 7, bytes(e)), idl, cut, fan), expect='over the 0x2000 script buffer')
    e = bytearray(ents[342])                                   # the exemption itself must still pass
    struct.pack_into('<H', e, 8, 4059)
    bufcheck.check_blobs(swap_entry(spt, 342, bytes(e)), idl, cut, fan)
    print('  PASSED  entry 342 (exempt) with its real header longest 4059')

    print('b. text box length')
    def add_box_units(u, n=250):
        i = next(k for k, v in enumerate(u) if v == 0xE100 or v == 0xE101)
        return u[:i + 1 + bufcheck.ARITY.get(u[i], 0)] + [0x41] * n + u[i + 1 + bufcheck.ARITY.get(u[i], 0):]
    src = ents[76]
    m = replace_row(src, 4, add_box_units)
    must_raise('entry 76 row 4: 250 units added to a box', lambda: bufcheck.check_blobs(swap_entry(spt, 76, m), idl, cut, fan), expect='over the 200 limit')

    loose = replace_row(ents[76], 4, lambda u: u + [0xE102] + [0x41] * 500)
    print('  b2. a 500-unit loose run after a close code is reported, not failed:')
    print('   ', bufcheck.check_blobs(swap_entry(spt, 76, loose), idl, cut, fan).split('(b)')[1].split('; (c)')[0].strip())

    print('c. exam rows')
    for i, r in ((453, 629), (458, 21)):
        m = replace_row(ents[i], r, lambda u: [0x41] * 64)
        must_raise('entry %d row %d: 64 plain units' % (i, r), lambda: bufcheck.check_blobs(swap_entry(spt, i, m), idl, cut, fan), expect='over the 63 limit')
    m = replace_row(ents[453], 629, lambda u: [0x41] * 63)
    bufcheck.check_blobs(swap_entry(spt, 453, m), idl, cut, fan)
    print('  PASSED  entry 453 row 629 with exactly 63 plain units')

    print('d. idlocal sizes')
    t = bufcheck._table(idl)
    bad = bytearray(idl)
    struct.pack_into('<I', bad, 100 * 8 + 4, (t[100][1] & 0x80000000) | ((t[100][1] & 0x7FFFFFFF) + 4))
    must_raise('entry 100 table size +4', lambda: bufcheck.check_blobs(spt, bytes(bad), cut, fan), expect='stream declares')
    bad = bytearray(idl)
    o = t[100][0]
    bad[o + 1:o + 4] = ((t[100][1] & 0x7FFFFFFF) + 4).to_bytes(3, 'little')
    must_raise('entry 100 stream header size +4 (table kept)', lambda: bufcheck.check_blobs(spt, bytes(bad), cut, fan), expect='stream declares')
    bad = bytearray(idl)
    o = t[25][0]
    bad[o + 1:o + 4] = ((t[25][1] & 0x7FFFFFFF) + 4).to_bytes(3, 'little')
    struct.pack_into('<I', bad, 25 * 8 + 4, 0x80000000 | ((t[25][1] & 0x7FFFFFFF) + 4))
    must_raise('entry 25 table and header +4 (stream too short)', lambda: bufcheck.check_blobs(spt, bytes(bad), cut, fan), expect='does not decode')
    bad = bytearray(idl)                                      # reaches the size-against-fan branch
    struct.pack_into('<I', bad, 100 * 8 + 4, (t[100][1] & 0x80000000) | ((t[100][1] & 0x7FFFFFFF) + 4))
    o = t[100][0]
    bad[o + 1:o + 4] = ((t[100][1] & 0x7FFFFFFF) + 4).to_bytes(3, 'little')
    must_raise('entry 100 table and header both +4 (vs fan)', lambda: bufcheck.check_blobs(spt, bytes(bad), cut, fan), expect="bytes, the fan's to")
    from choice_strips import rebuild, Idlocal                          # entry 25 back to literal-only storage
    lit = rebuild(idl, {25: Idlocal(idl).blob(25)})
    must_raise('entry 25 stored literal-only', lambda: bufcheck.check_blobs(spt, lit, cut, fan), expect='over the 16384 limit')
    must_raise('idlocal one entry short', lambda: bufcheck.check_idlocal(idl[:0] + struct.pack('<I', 8 * (len(t) - 1)) + idl[4:(len(t) - 1) * 8] + idl[len(t) * 8:], fan), expect='entries, the fan has')

    print('z. "Commence" cut between its two halves (idlocal 25)')
    b25 = bytearray(Idlocal(idl).blob(25))
    rgcn = struct.unpack_from('<I', b25, 8)[0]
    char = b25.index(b'RAHC', rgcn)
    data = char + 8 + struct.unpack_from('<I', b25, char + 8 + 20)[0]
    mapping = struct.unpack_from('<I', b25, struct.unpack_from('<I', b25, 0)[0] + 24 + 8)[0]
    unit = 32 * (1 << (mapping & 3))
    for ty in range(2, 6):                                             # fill on the last column of field 192
        for y in range(8):
            b25[data + 192 * unit + (ty * 8 + 7) * 32 + y * 4 + 3] = 0x10 | (b25[data + 192 * unit + (ty * 8 + 7) * 32 + y * 4 + 3] & 15)
    must_raise('letter fill on the cut', lambda: bufcheck.check_commence(bytes(b25)), expect='through a letter')

    print('d2. Promise Notebook title strip (idlocal entry 172, real LZ11 bound by its literal-only size)')
    ext172 = bufcheck._extents(t, len(idl))[172]
    print('  built entry 172: stored extent %d, fan %d, literal-only bound %d' % (
        ext172[1] - ext172[0], (lambda tf: bufcheck._extents(tf, len(fan))[172][1] - bufcheck._extents(tf, len(fan))[172][0])(bufcheck._table(fan)),
        1312 + (1312 + 7) // 8 + 4))
    raw172 = lz11.decompress(idl[ext172[0]:ext172[1]])
    lit172 = rebuild(idl, {172: raw172})                        # literal-only: exactly the bound, passes
    print('  PASSED  literal-only form (the bound itself):', bufcheck.check_idlocal(lit172, fan)[0], 'entries')

    def grow(container, e, k):
        """container with entry e's slot k bytes longer (zero tail), later offsets moved."""
        tt = bufcheck._table(container)
        ex = bufcheck._extents(tt, len(container))
        out = bytearray(container[:ex[e][1]]) + bytes(k) + container[ex[e][1]:]
        for j in range(len(tt)):
            if tt[j][0] >= ex[e][1]:
                struct.pack_into('<I', out, j * 8, tt[j][0] + k)
        return bytes(out)
    must_raise('entry 172 literal-only plus 8 bytes (over its bound)', lambda: bufcheck.check_idlocal(grow(lit172, 172, 8), fan), expect='of its literal-only form')
    bad = bytearray(idl)
    struct.pack_into('<I', bad, 172 * 8 + 4, t[172][1] & 0x7FFFFFFF)
    must_raise('entry 172 no longer flagged as an LZ11 stream', lambda: bufcheck.check_idlocal(bytes(bad), fan), expect='expected to be an LZ11 stream')
    short = bytearray(idl)
    short[ext172[0] + 40:ext172[1]] = bytes(ext172[1] - ext172[0] - 40)
    must_raise('entry 172 stream cut short (does not decode to its size)', lambda: bufcheck.check_idlocal(bytes(short), fan), expect='does not decode')

    print('e. cutdata slot 47')
    tc = bufcheck._table(cut)
    o, s = tc[bufcheck.CUT_SLOT]
    live = sorted(q for q, _z in tc if q > o)
    blob = bytearray(lz11.decompress(cut[o:live[0]]))
    b17 = bytearray(blob)
    struct.pack_into('<H', b17, 4, 17)
    must_raise('slot 47 records 2 -> 17', lambda: bufcheck.check_blobs(spt, idl, cut_with(cut, bytes(b17)), fan), expect='over the 16-entry array')
    big = bytes(blob) + bytes(1700 - len(blob))
    must_raise('slot 47 decoded size %d -> 1700' % len(blob), lambda: bufcheck.check_blobs(spt, idl, cut_with(cut, big), fan), expect="the fan's largest slot has")
    b16 = bytearray(blob)
    struct.pack_into('<H', b16, 4, 16)
    b16 = bytes(b16) + bytes(1604 - len(b16))
    bufcheck.check_blobs(spt, idl, cut_with(cut, b16), fan)
    print('  PASSED  slot 47 at exactly 16 records and 1604 bytes')
    print('f. logic keyword cards')
    import logic_cards as L
    built = bufcheck.rom_file(rom, 'jpn/logic_keyword_local.bin')
    fan_l = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'logic_keyword_local.bin'), 'rb').read()
    print('  clean:', bufcheck.check_logic_cards(built, fan_l))

    def _swap(data, e, sub):
        """logic_keyword_local.bin with entry e replaced by sub (appended, table repointed)."""
        out = bytearray(data)
        while len(out) % 4:
            out += bytes(1)
        off = len(out)
        out += sub
        struct.pack_into('<II', out, e * 8, off, len(sub))
        return bytes(out)

    print('  fan file as built (fan cards kept whole pass):', bufcheck.check_logic_cards(fan_l, fan_l))
    must_raise('a card with no fan counterpart', lambda: bufcheck.check_logic_cards(_swap(built, 242, L.table(fan_l)[242]), fan_l), expect='has no fan card')
    parts = L.sub_split(L.table(built)[244])
    g = bytearray(parts[2])
    fg = L.sub_split(L.table(fan_l)[244])[2]
    g[0x530:0x630] = fg[0x530:0x630]
    parts[2] = bytes(g)
    must_raise('card 244 rewritten but the fan tail bytes put back', lambda: bufcheck.check_logic_cards(_swap(built, 244, L.sub_join(parts)), fan_l), expect='are still the fan tail')
    parts = L.sub_split(L.table(built)[243])
    parts[2] = parts[2][:0x30 + 1280]
    must_raise('card 243 RGCN part cut to 1280 tile bytes (OBJs reach 1536)', lambda: bufcheck.check_logic_cards(_swap(built, 243, L.sub_join(parts)), fan_l), expect='but the RGCN part holds only')
    print('  sizes and names of the rewritten cards (clean):', bufcheck.check_logic_sizes(built, fan_l),
          'rewritten,', bufcheck.check_logic_names(built, fan_l), 'punctuation-matched cards named')
    from title_text import repack
    from title_version import _store
    tb = L.table(built)
    must_raise('card 41 decodes 4 bytes longer than the fan card',
               lambda: bufcheck.check_logic_sizes(repack(built, {41: tb[41] + bytes(4)}), fan_l), expect='the fan card to')
    pt = bufcheck._table(built)
    ext = bufcheck._extents(pt, len(built))

    def _relay(e, stored, size):
        """logic_keyword_local.bin laid out afresh with slot e holding `stored` and size field `size`
        (every other slot keeps its own bytes and size field, so no neighbour's extent is disturbed)."""
        n = len(pt); table = bytearray(n * 8); body = bytearray()
        for i, (o, z) in enumerate(pt):
            if not o:
                struct.pack_into('<II', table, i * 8, 0, z)
                continue
            raw = stored if i == e else built[ext[i][0]:ext[i][1]]
            while (n * 8 + len(body)) % 4:
                body += bytes(1)
            struct.pack_into('<II', table, i * 8, n * 8 + len(body), size if i == e else z)
            body += raw
        return bytes(table + body)

    must_raise('card 41 stored raw, the fan card compressed',
               lambda: bufcheck.check_logic_sizes(_relay(41, tb[41], len(tb[41])), fan_l), expect='is stored raw, the fan card compressed')
    must_raise('card 41 stored 64 bytes over the literal-only form',
               lambda: bufcheck.check_logic_sizes(_relay(41, _store(tb[41]) + bytes(64), pt[41][1]), fan_l), expect='the literal-only form needs')
    boundary = bufcheck.check_logic_sizes(_relay(41, _store(tb[41]), pt[41][1]), fan_l)
    print('  PASSED  card 41 re-laid out at the literal-only size (%d rewritten)' % boundary)
    bad = bytearray(built)
    struct.pack_into('<II', bad, 41 * 8, pt[41][0], (pt[41][1] & 0x80000000) | (pt[41][1] & 0x7FFFFFFF) + 4)
    must_raise('card 41 table size field +4', lambda: bufcheck.check_logic_sizes(bytes(bad), fan_l), expect='table size field')
    for e in (41, 175, 61, 255):
        must_raise('card %d put back to the fan drawing (a name that stopped matching)' % e,
                   lambda e=e: bufcheck.check_logic_names(repack(built, {e: L.table(fan_l)[e]}), fan_l), expect='still has the fan drawing')
    must_raise('the fan file as built has none of the six named', lambda: bufcheck.check_logic_names(fan_l, fan_l), expect='still has the fan drawing')
    print('g. bag model texture (jpn/modelitemlocal.bin entry 1)')
    from choice_strips import rebuild
    built_m = bufcheck.rom_file(rom, 'jpn/modelitemlocal.bin')
    fan_m = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'modelitemlocal.bin'), 'rb').read()
    print('  clean:', bufcheck.check_model_item(built_m, fan_m))
    print('  fan file as it is:', bufcheck.check_model_item(fan_m, fan_m))
    tm = bufcheck._table(fan_m)
    blob1 = lz11.decompress(fan_m[tm[1][0]:bufcheck._extents(tm, len(fan_m))[1][1]])
    must_raise('entry 1 stored literal-only (bigger than the fan\'s)',
               lambda: bufcheck.check_model_item(rebuild(fan_m, {1: blob1}), fan_m), expect="over the fan's")
    must_raise('entry 1 decoded one byte longer',
               lambda: bufcheck.check_model_item(rebuild(fan_m, {1: blob1 + b'\0'}, lz=(1,)), fan_m), expect='table field')
    bad = bytearray(blob1)
    bad[0:4] = b'XXXX'
    must_raise('entry 1 no longer a BTX0', lambda: bufcheck.check_model_item(rebuild(fan_m, {1: bytes(bad)}, lz=(1,)), fan_m), expect='is not a BTX0')
    blob0 = lz11.decompress(fan_m[tm[0][0]:bufcheck._extents(tm, len(fan_m))[0][1]])
    must_raise('entry 0 changed', lambda: bufcheck.check_model_item(rebuild(fan_m, {0: blob0[:-1] + b'\x01'}, lz=(0,)), fan_m), expect="is not the fan's bytes")
    bad = bytearray(fan_m)
    struct.pack_into('<I', bad, 8 + 4, tm[1][1] + 4)
    must_raise('entry 1 table size +4', lambda: bufcheck.check_model_item(bytes(bad), fan_m), expect='table field')
    must_raise('one entry short', lambda: bufcheck.check_model_item(
        struct.pack('<I', 8 * (len(tm) - 1)) + fan_m[4:(len(tm) - 1) * 8] + fan_m[len(tm) * 8:], fan_m), expect='entries, the fan has')
    print('h. room names (jpn/idlocal.bin 321 324 327, jpn/cutobj_local.bin 10)')
    from choice_strips import Idlocal
    built_i = bufcheck.rom_file(rom, 'jpn/idlocal.bin')
    built_c = bufcheck.rom_file(rom, 'jpn/cutobj_local.bin')
    fan_c = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'cutobj_local.bin'), 'rb').read()
    print('  clean:', bufcheck.check_rooms(built_i, fan, built_c, fan_c))
    print('  fan files as they are:', bufcheck.check_rooms(fan, fan, fan_c, fan_c))
    bi, ci = Idlocal(built_i), Idlocal(built_c)
    for e in bufcheck.ROOM_IDLOCAL:
        raw = bi.blob(e)
        must_raise('idlocal %d stored literal-only (bigger than the fan\'s)' % e,
                   lambda: bufcheck.check_rooms(rebuild(built_i, {e: raw}), fan, built_c, fan_c), expect="over the fan's")
        must_raise('idlocal %d decoded one byte longer' % e,
                   lambda: bufcheck.check_rooms(rebuild(built_i, {e: raw + b'\0'}, lz=(e,)), fan, built_c, fan_c), expect='table field')
    bad = bytearray(built_i)
    ti = bufcheck._table(built_i)
    struct.pack_into('<I', bad, 321 * 8 + 4, ti[321][1] & 0x7FFFFFFF)      # compressed flag cleared
    must_raise('idlocal 321 table says stored raw', lambda: bufcheck.check_rooms(bytes(bad), fan, built_c, fan_c), expect='table field')
    raw = ci.blob(bufcheck.ROOM_CUTOBJ)
    must_raise('cutobj_local 10 stored literal-only', lambda: bufcheck.check_rooms(built_i, fan, rebuild(built_c, {10: raw}), fan_c), expect="over the fan's")
    must_raise('cutobj_local 10 decoded one byte longer',
               lambda: bufcheck.check_rooms(built_i, fan, rebuild(built_c, {10: raw + b'\0'}, lz=(10,)), fan_c), expect='table field')
    tcc = bufcheck._table(built_c)
    other = ci.blob(0)
    must_raise('cutobj_local entry 0 changed',
               lambda: bufcheck.check_rooms(built_i, fan, rebuild(built_c, {0: other[:-1] + bytes([other[-1] ^ 1])}, lz=(0,)), fan_c), expect="is not the fan's bytes")
    bad = bytearray(built_c)
    struct.pack_into('<I', bad, 10 * 8 + 4, tcc[10][1] + 4)
    must_raise('cutobj_local 10 table size +4', lambda: bufcheck.check_rooms(built_i, fan, bytes(bad), fan_c), expect='table field')
    must_raise('cutobj_local one entry short', lambda: bufcheck.check_rooms(
        built_i, fan, struct.pack('<I', 8 * (len(tcc) - 1)) + built_c[4:(len(tcc) - 1) * 8] + built_c[len(tcc) * 8:], fan_c), expect='entries, the fan has')
    print('i. opening card (jpn/opening_local.bin entries 13/14)')
    import opening_card as oc
    built_o = bufcheck.rom_file(rom, 'jpn/opening_local.bin')
    fan_o = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'opening_local.bin'), 'rb').read()
    print('  clean:', bufcheck.check_opening_card(built_o, fan_o))
    print('  fan file as it is:', bufcheck.check_opening_card(fan_o, fan_o))
    g13, s13, _c = oc.entry(built_o, 13)
    fan_s13 = len(oc.entry(fan_o, 13)[1])
    lit = bytearray(b'\x11' + len(g13).to_bytes(3, 'little'))
    for p in range(0, len(g13), 8):
        lit.append(0); lit += g13[p:p + 8]

    def with13(stored13):
        """built_o with entry 13 replaced by the given stored bytes, table field kept."""
        t = bufcheck._table(built_o)
        ext = bufcheck._extents(t, len(built_o))
        a, b = ext[13]
        out = bytearray(built_o[:a]) + stored13
        shift = len(out) - b
        out += built_o[b:]
        for i, (o, s) in enumerate(t):
            if o > a:
                struct.pack_into('<I', out, i * 8, o + shift)
        return bytes(out)

    must_raise('entry 13 stored literal-only (%d bytes, fan %d)' % (len(lit), fan_s13), lambda: bufcheck.check_opening_card(with13(bytes(lit)), fan_o), expect="over the fan's")
    real = lz11.compress(g13)
    print('  entry 13 padded to exactly the fan\'s stored size passes:',
          bufcheck.check_opening_card(with13(real + bytes(fan_s13 - len(real))), fan_o))
    must_raise('entry 13 one byte over the fan\'s stored size',
               lambda: bufcheck.check_opening_card(with13(real + bytes(fan_s13 - len(real) + 1)), fan_o), expect="over the fan's")
    must_raise('entry 13 decoded one byte longer', lambda: bufcheck.check_opening_card(
        oc.rebuild(built_o, {13: g13 + b'\0'}, lz=(13,)), fan_o), expect='table field')
    bad = bytearray(g13)
    bad[0:4] = b'XXXX'
    must_raise('entry 13 no longer an RGCN', lambda: bufcheck.check_opening_card(oc.rebuild(built_o, {13: bytes(bad)}, lz=(13,)), fan_o), expect='is not an RGCN')
    must_raise('entry 13 stored uncompressed', lambda: bufcheck.check_opening_card(oc.rebuild(built_o, {13: g13}), fan_o), expect='table field')
    p14 = oc.entry(built_o, 14)[0]
    must_raise('entry 14 stored as LZ11', lambda: bufcheck.check_opening_card(oc.rebuild(built_o, {14: p14}, lz=(14,)), fan_o), expect='table field')
    c12 = bytearray(oc.entry(built_o, 12)[0])
    c12[-1] ^= 1
    must_raise('entry 12 (cells) changed', lambda: bufcheck.check_opening_card(oc.rebuild(built_o, {12: bytes(c12)}, lz=(12,)), fan_o), expect="is not the fan's data")
    a11 = bytearray(oc.entry(built_o, 11)[0])
    a11[-1] ^= 1
    must_raise('entry 11 (animation) changed', lambda: bufcheck.check_opening_card(oc.rebuild(built_o, {11: bytes(a11)}, lz=(11,)), fan_o), expect="is not the fan's data")
    to = bufcheck._table(built_o)
    bad = bytearray(built_o)
    struct.pack_into('<I', bad, 13 * 8 + 4, to[13][1] + 4)
    must_raise('entry 13 table size +4', lambda: bufcheck.check_opening_card(bytes(bad), fan_o), expect='table field')
    print('j. evidence icons (com/idcom.bin entries 281, 573, 575 and their palettes)')
    built_ic = bufcheck.rom_file(rom, 'com/idcom.bin')
    fan_ic = open(os.path.join(dumpdir, 'ds_fan', 'com', 'idcom.bin'), 'rb').read()
    print('  clean:', bufcheck.check_idcom_icons(built_ic, fan_ic))
    print('  fan file as it is (no icon redrawn):', bufcheck.check_idcom_icons(fan_ic, fan_ic))
    tic = bufcheck._table(fan_ic)
    eic = bufcheck._extents(bufcheck._table(built_ic), len(built_ic))      # the built file's extents (it is laid out again when an icon is stored larger)
    fic = bufcheck._extents(tic, len(fan_ic))

    def put(container, e, raw):
        """container with entry e's slot overwritten in place by `raw` (zero padded to the slot)."""
        a, b = eic[e]
        if len(raw) > b - a:
            raise SystemExit("test setup: %d bytes do not fit entry %d's %d" % (len(raw), e, b - a))
        out = bytearray(container)
        out[a:b] = raw + bytes(b - a - len(raw))
        return bytes(out)

    def dec(container, e):
        return lz11.decompress(container[eic[e][0]:eic[e][1]])

    must_raise('file one byte longer', lambda: bufcheck.check_idcom_icons(built_ic + bytes(1), fan_ic), expect='expected (file length')
    # the container laid out again (idcom_icons.relayout): what a damaged layout looks like
    import idcom_icons as _I
    bti = bufcheck._table(built_ic)
    bad = bytearray(built_ic)
    struct.pack_into('<I', bad, (len(bti) - 1) * 8, len(built_ic) - 4)
    must_raise('relaid file: terminator slot is not the file length', lambda: bufcheck.check_idcom_icons(bytes(bad), fan_ic), expect='expected (file length')
    bad = bytearray(built_ic)
    ia, ib = 10, 11
    oa, ob = struct.unpack_from('<I', bad, ia * 8)[0], struct.unpack_from('<I', bad, ib * 8)[0]
    struct.pack_into('<I', bad, ia * 8, ob)
    struct.pack_into('<I', bad, ib * 8, oa)
    must_raise('relaid file: two entries swapped in the table', lambda: bufcheck.check_idcom_icons(bytes(bad), fan_ic), expect="not in the fan's order")
    d575_all = lz11.decompress(built_ic[eic[575][0]:eic[575][1]])
    lit = bytearray(b'\x11' + len(d575_all).to_bytes(3, 'little'))
    for q in range(0, len(d575_all), 8):
        lit.append(0)
        lit += d575_all[q:q + 8]
    must_raise("relaid file: icon 575 stored larger than the fan's (not one of the grown icons)", lambda: bufcheck.check_idcom_icons(
        _I.relayout(built_ic, {575: bytes(lit)}), fan_ic), expect="over the fan's")
    bad = bytearray(_I.relayout(built_ic, {563: lz11.compress(lz11.decompress(built_ic[eic[563][0]:eic[563][1]]) + bytes(8))}))
    struct.pack_into('<I', bad, 563 * 8 + 4, 0x80000000 | 2328)
    must_raise('relaid file: a column +8 icon (563) decoded over the 2,320 byte block', lambda: bufcheck.check_idcom_icons(
        bytes(bad), fan_ic), expect='block holds')
    end563 = eic[563][1]
    shifted = bytearray(built_ic[:end563] + bytes(1) + built_ic[end563:])
    for k in range(len(bti)):
        o_ = struct.unpack_from('<I', shifted, k * 8)[0]
        if o_ >= end563:
            struct.pack_into('<I', shifted, k * 8, o_ + 1)
    must_raise('relaid file: every later offset one byte odd (alignment)', lambda: bufcheck.check_idcom_icons(
        bytes(shifted), fan_ic), expect='multiple of four')
    bad = bytearray(built_ic)
    struct.pack_into('<I', bad, 281 * 8 + 4, tic[281][1] + 4)
    must_raise('entry 281 table size +4', lambda: bufcheck.check_idcom_icons(bytes(bad), fan_ic), expect='a table size field differs')
    bad = bytearray(built_ic)
    bad[eic[0][0]] ^= 1
    must_raise('entry 0 (another entry) changed', lambda: bufcheck.check_idcom_icons(bytes(bad), fan_ic), expect="is not the fan's bytes")
    d575 = dec(built_ic, 575)
    must_raise('icon 575 stream cut short (does not decode inside its slot)', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 575, built_ic[eic[575][0]:eic[575][1]][:300]), fan_ic), expect='does not decode')
    must_raise('icon 575 decoded one byte longer (stream header disagrees)', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 575, lz11.compress(d575 + bytes(1))), fan_ic), expect='stream declares')
    bad = bytearray(d575)
    bad[5] ^= 0xFF
    must_raise('icon 575 cell data changed (outside the tile data)', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 575, lz11.compress(bytes(bad))), fan_ic), expect='outside its tile data')
    s0, s1 = bufcheck._tile_span(d575, 'test')
    bad = bytearray(d575)
    for k in range(s0, s0 + 32):
        bad[k] = 0
    must_raise('icon 575 first tile all index 0 (transparent holes)', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 575, lz11.compress(bytes(bad))), fan_ic), expect='the transparent key')
    pal = built_ic[eic[574][0]:eic[574][1]]
    bad = bytearray(pal)
    bad[0x10] ^= 1
    must_raise('palette 574 header byte changed', lambda: bufcheck.check_idcom_icons(put(built_ic, 574, bytes(bad)), fan_ic), expect='outside colours 1-15')
    bad = bytearray(pal)
    bad[0x28] ^= 1
    must_raise('palette 574 key colour changed', lambda: bufcheck.check_idcom_icons(put(built_ic, 574, bytes(bad)), fan_ic), expect='outside colours 1-15')
    bad = bytearray(pal)
    bad[0x28 + 32] ^= 1
    must_raise('palette 574 trailer changed', lambda: bufcheck.check_idcom_icons(put(built_ic, 574, bytes(bad)), fan_ic), expect='outside colours 1-15')
    must_raise('icon 281 stream is garbage', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 281, b'\x11' + bytes(40)), fan_ic), expect='stream declares')
    print('k. nameplates (idlocal entries of plates.PLATES, real LZ11, fan slot or the listed excess)')
    from plates import PLATES
    from choice_strips import rebuild as idl_rebuild
    print('  clean:', len(bufcheck.check_plates(idl, fan)), 'plates; fan file as it is:', len(bufcheck.check_plates(fan, fan)), 'plates')
    tk = bufcheck._table(idl)
    ek = bufcheck._extents(tk, len(idl))

    def kgrow(container, e, n):
        """container with entry e's slot n bytes longer (zero tail), later offsets moved."""
        tt = bufcheck._table(container)
        ex = bufcheck._extents(tt, len(container))
        out = bytearray(container[:ex[e][1]]) + bytes(n) + container[ex[e][1]:]
        for j in range(len(tt)):
            if tt[j][0] >= ex[e][1]:
                struct.pack_into('<I', out, j * 8, tt[j][0] + n)
        return bytes(out)

    def kraw(e):
        return lz11.decompress(idl[ek[e][0]:ek[e][1]])

    e_in, e_over = 41, 50          # Hart (fits its slot, 184 of 192), Carcerato (listed over: 232 of 224)
    ext_in, ext_over = ek[e_in][1] - ek[e_in][0], ek[e_over][1] - ek[e_over][0]
    print('  entry %d stored %d of the fan\'s slot; entry %d stored %d, allowed %d' % (
        e_in, ext_in, e_over, ext_over, bufcheck.PLATE_STORED_OVER[e_over]))
    must_raise('entry %d (Hart) stored literal-only (708 bytes)' % e_in,
               lambda: bufcheck.check_plates(idl_rebuild(idl, {e_in: kraw(e_in)}), fan), expect='over its')
    must_raise('entry 63 (Excelsius, listed over) stored literal-only', lambda: bufcheck.check_plates(idl_rebuild(idl, {63: kraw(63)}), fan), expect='over its')
    must_raise('entry %d slot 12 bytes longer (over the fan\'s 192)' % e_in, lambda: bufcheck.check_plates(kgrow(idl, e_in, 12), fan), expect='over its')
    must_raise('entry %d slot 4 bytes over its listed %d' % (e_over, bufcheck.PLATE_STORED_OVER[e_over]),
               lambda: bufcheck.check_plates(kgrow(idl, e_over, 4), fan), expect='over its')
    d1 = bytearray(kraw(e_in))
    must_raise('entry %d decoded one byte longer' % e_in, lambda: bufcheck.check_plates(idl_rebuild(idl, {e_in: bytes(d1) + b'\0'}, lz=(e_in,)), fan), expect='table field')
    bad = bytearray(idl)
    struct.pack_into('<I', bad, e_in * 8 + 4, tk[e_in][1] & 0x7FFFFFFF)
    must_raise('entry %d no longer flagged as an LZ11 stream' % e_in, lambda: bufcheck.check_plates(bytes(bad), fan), expect='table field')
    bad = bytearray(idl)
    struct.pack_into('<I', bad, e_in * 8 + 4, tk[e_in][1] + 8)
    must_raise('entry %d table size +8' % e_in, lambda: bufcheck.check_plates(bytes(bad), fan), expect='table field')
    hd = bytearray(d1)
    hd[5] ^= 0xFF
    must_raise('entry %d changed outside its tile data' % e_in, lambda: bufcheck.check_plates(idl_rebuild(idl, {e_in: bytes(hd)}, lz=(e_in,)), fan), expect='outside its tile data')
    short = bytearray(idl)
    short[ek[e_in][0] + 40:ek[e_in][1]] = bytes(ext_in - 40)
    must_raise('entry %d stream cut short' % e_in, lambda: bufcheck.check_plates(bytes(short), fan), expect='does not decode')
    must_raise('entry 27 (Edgeworth, not redrawn) changed', lambda: bufcheck.check_plates(idl_rebuild(idl, {27: lz11.decompress(idl[ek[27][0]:ek[27][1]])[:-1] + b'\1'}, lz=(27,)), fan), expect="is not the fan's bytes")
    must_raise('entry 27 (not redrawn) stored literal-only', lambda: bufcheck.check_plates(idl_rebuild(idl, {27: lz11.decompress(idl[ek[27][0]:ek[27][1]])}), fan), expect="is not the fan's bytes")
    saved_over = dict(bufcheck.PLATE_STORED_OVER)
    try:
        bufcheck.PLATE_STORED_OVER[e_in] = 2000
        must_raise('PLATE_STORED_OVER allowing more than the literal-only form', lambda: bufcheck.check_plates(idl, fan), expect='PLATE_STORED_OVER allows')
        bufcheck.PLATE_STORED_OVER[e_in] = 100
        must_raise('PLATE_STORED_OVER allowing less than the fan\'s slot', lambda: bufcheck.check_plates(idl, fan), expect='PLATE_STORED_OVER allows')
        del bufcheck.PLATE_STORED_OVER[e_in]
        bufcheck.PLATE_STORED_OVER[e_over] = ext_over - 4
        must_raise('entry %d listed with a limit below what it stores' % e_over, lambda: bufcheck.check_plates(idl, fan), expect='over its')
        bufcheck.PLATE_STORED_OVER.clear()
        must_raise('PLATE_STORED_OVER emptied (the over-slot plates are no longer allowed)', lambda: bufcheck.check_plates(idl, fan), expect='over its')
    finally:
        bufcheck.PLATE_STORED_OVER.clear(); bufcheck.PLATE_STORED_OVER.update(saved_over)
    print('  PASSED  entry %d at exactly its listed %d bytes' % (e_over, ext_over), bufcheck.check_plates(idl, fan)[e_over])
    print('o. Bigg Building (idlocal 328 331 334 337 340 343, upcut_local 208 244 246 264 278 280 282, cutobj_local 26)')
    built_u = bufcheck.rom_file(rom, 'jpn/upcut_local.bin')
    fan_u = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'upcut_local.bin'), 'rb').read()
    built_i = bufcheck.rom_file(rom, 'jpn/idlocal.bin')
    built_c = bufcheck.rom_file(rom, 'jpn/cutobj_local.bin')
    fan_c = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'cutobj_local.bin'), 'rb').read()
    from choice_strips import Idlocal
    print('  clean:', bufcheck.check_bigg(built_i, fan, built_u, fan_u, built_c, fan_c))
    print('  fan files as they are:', bufcheck.check_bigg(fan, fan, fan_u, fan_u, fan_c, fan_c))
    bi, bu, bc = Idlocal(built_i), Idlocal(built_u), Idlocal(built_c)
    for e in bufcheck.BIGG_IDLOCAL:
        raw = bi.blob(e)
        must_raise('idlocal %d stored literal-only (bigger than the fan\'s)' % e,
                   lambda: bufcheck.check_bigg(rebuild(built_i, {e: raw}), fan, built_u, fan_u, built_c, fan_c), expect="over the fan's")
        must_raise('idlocal %d decoded one byte longer' % e,
                   lambda: bufcheck.check_bigg(rebuild(built_i, {e: raw + b'\0'}, lz=(e,)), fan, built_u, fan_u, built_c, fan_c), expect='table field')
    for e in bufcheck.BIGG_UPCUT:
        raw = bu.blob(e)
        must_raise('upcut_local %d stored literal-only (bigger than the fan\'s)' % e,
                   lambda: bufcheck.check_bigg(built_i, fan, rebuild(built_u, {e: raw}), fan_u, built_c, fan_c), expect="over the fan's")
        must_raise('upcut_local %d decoded one byte longer' % e,
                   lambda: bufcheck.check_bigg(built_i, fan, rebuild(built_u, {e: raw + b'\0'}, lz=(e,)), fan_u, built_c, fan_c), expect='table field')
    raw = bc.blob(bufcheck.BIGG_CUTOBJ)
    must_raise('cutobj_local 26 stored literal-only',
               lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u, rebuild(built_c, {26: raw}), fan_c), expect="over the fan's")
    must_raise('cutobj_local 26 decoded one byte longer',
               lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u, rebuild(built_c, {26: raw + b'\0'}, lz=(26,)), fan_c), expect='table field')
    raw = bc.blob(bufcheck.PATCH_CUTOBJ)
    must_raise('cutobj_local 18 stored literal-only',
               lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u, rebuild(built_c, {18: raw}), fan_c), expect="over the fan's")
    must_raise('cutobj_local 18 decoded one byte longer',
               lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u, rebuild(built_c, {18: raw + b'\0'}, lz=(18,)), fan_c), expect='table field')
    tcc = bufcheck._table(built_c)
    other = bc.blob(0)
    must_raise('cutobj_local entry 0 changed',
               lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u,
                                           rebuild(built_c, {0: other[:-1] + bytes([other[-1] ^ 1])}, lz=(0,)), fan_c), expect="is not the fan's bytes")
    bad = bytearray(built_c)
    struct.pack_into('<I', bad, 26 * 8 + 4, tcc[26][1] + 4)
    must_raise('cutobj_local 26 table size +4', lambda: bufcheck.check_bigg(built_i, fan, built_u, fan_u, bytes(bad), fan_c), expect='table field')
    bad = bytearray(built_i)
    ti = bufcheck._table(built_i)
    struct.pack_into('<I', bad, 340 * 8 + 4, ti[340][1] & 0x7FFFFFFF)       # compressed flag cleared
    must_raise('idlocal 340 table says stored raw', lambda: bufcheck.check_bigg(bytes(bad), fan, built_u, fan_u, built_c, fan_c), expect='table field')
    tuc = bufcheck._table(built_u)
    bad = bytearray(built_u)
    struct.pack_into('<I', bad, 264 * 8 + 4, tuc[264][1] + 4)
    must_raise('upcut_local 264 table size +4', lambda: bufcheck.check_bigg(built_i, fan, bytes(bad), fan_u, built_c, fan_c), expect='table field')
    short = bytearray(built_u)
    ext = bufcheck._extents(tuc, len(built_u))[264]
    short[ext[0] + 40:ext[1]] = bytes(ext[1] - ext[0] - 40)
    must_raise('upcut_local 264 stream cut short', lambda: bufcheck.check_bigg(built_i, fan, bytes(short), fan_u, built_c, fan_c), expect='does not decode')
    must_raise('cutobj_local one entry short', lambda: bufcheck.check_bigg(
        built_i, fan, built_u, fan_u,
        struct.pack('<I', 8 * (len(tcc) - 1)) + built_c[4:(len(tcc) - 1) * 8] + built_c[len(tcc) * 8:], fan_c), expect='entries, the fan has')
    print('l. marker letters (jpn/cutobj_local.bin %s)' % ' '.join(str(e) for e in bufcheck.MARKER_CUTOBJ))
    print('  clean:', bufcheck.check_markers(built_c, fan_c))
    print('  fan file as it is:', bufcheck.check_markers(fan_c, fan_c))
    for e in bufcheck.MARKER_CUTOBJ:
        raw = bc.blob(e)
        must_raise('cutobj_local %d stored literal-only (bigger than the fan\'s)' % e,
                   lambda: bufcheck.check_markers(rebuild(built_c, {e: raw}), fan_c), expect="over the fan's")
        must_raise('cutobj_local %d decoded one byte longer' % e,
                   lambda: bufcheck.check_markers(rebuild(built_c, {e: raw + b'\0'}, lz=(e,)), fan_c), expect='table field')
        bad = bytearray(built_c)
        struct.pack_into('<I', bad, e * 8 + 4, tcc[e][1] + 4)
        must_raise('cutobj_local %d table size +4' % e, lambda: bufcheck.check_markers(bytes(bad), fan_c), expect='table field')
    # a marker entry that only this step changes: a byte outside the tile data (the first cell list byte after the header)
    e = 22
    raw = bytearray(bc.blob(e))
    o = struct.unpack_from('<3I', raw, 0)
    raw[o[0] + 0x20] ^= 1
    must_raise('cutobj_local 22 cell data changed', lambda: bufcheck.check_markers(rebuild(built_c, {e: bytes(raw)}, lz=(e,)), fan_c), expect='outside its tile data')
    raw = bytearray(bc.blob(e))
    raw[o[2] + 4] ^= 1
    must_raise('cutobj_local 22 tile bank header changed', lambda: bufcheck.check_markers(rebuild(built_c, {e: bytes(raw)}, lz=(e,)), fan_c), expect='outside its tile data')
    other = bc.blob(0)
    must_raise('cutobj_local entry 0 changed',
               lambda: bufcheck.check_markers(rebuild(built_c, {0: other[:-1] + bytes([other[-1] ^ 1])}, lz=(0,)), fan_c), expect="is not the fan's bytes")
    must_raise('cutobj_local one entry short', lambda: bufcheck.check_markers(
        struct.pack('<I', 8 * (len(tcc) - 1)) + built_c[4:(len(tcc) - 1) * 8] + built_c[len(tcc) * 8:], fan_c), expect='entries, the fan has')
    print('m. item pictures (jpn/upcut_local.bin %s, com/idcom.bin 327, com/logic_keyword.bin %s)'
          % (list(bufcheck.ITEM_UPCUT), sorted(bufcheck.LOGIC_ICON_ENTRIES)))
    import choice_strips as cs
    built_up = bufcheck.rom_file(rom, 'jpn/upcut_local.bin')
    fan_up = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'upcut_local.bin'), 'rb').read()
    print('  clean:', bufcheck.check_item_pics(built_up, fan_up))
    print('  fan file as it is (no picture re-lettered):', bufcheck.check_item_pics(fan_up, fan_up))
    idl = cs.Idlocal(built_up)

    def content(e):
        b = idl.blob(e)
        return b if idl.ents[e][1] & 0x80000000 else b[:idl.ents[e][1]]

    def head_flip(dec):
        """dec with one bit flipped in the RGCN's CHAR header (RAHC+8, the tile height), the magic kept: a change
        outside the tile data that is still an RGCN."""
        g = 0 if dec[:4] == b'RGCN' else struct.unpack_from('<3I', dec, 0)[2]
        assert dec[g:g + 4] == b'RGCN' and dec[g + 16:g + 20] == b'RAHC'
        out = bytearray(dec)
        out[g + 24] ^= 1
        return bytes(out)

    def slot_cut(container, e, n):
        """container with the last n bytes of entry e's slot removed and every later offset moved back: the
        stream is cut short and no longer decodes inside its slot."""
        tt = bufcheck._table(container)
        ex = bufcheck._extents(tt, len(container))
        out = bytearray(container[:ex[e][1] - n]) + container[ex[e][1]:]
        for j in range(len(tt)):
            if tt[j][0] >= ex[e][1]:
                struct.pack_into('<I', out, j * 8, tt[j][0] - n)
        return bytes(out)

    # the palette-changed test below rebuilds the palette entry as LZ11, so e0 is the first picture whose palette entry is stored that way
    # (entry 2, the newspaper page, has an uncompressed palette)
    _tb = bufcheck._table(built_up)
    e0 = next(e for e in bufcheck.ITEM_UPCUT if _tb[e + 1][1] & 0x80000000)
    e1 = bufcheck.ITEM_UPCUT[-1]
    d0 = content(e0)
    must_raise('upcut picture stored uncompressed form (over the fan\'s bytes)', lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {e1: content(e1)}), fan_up), expect="over the fan's")
    must_raise('upcut picture decoded one byte longer', lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {e0: d0 + b'\0'}, lz=(e0,)), fan_up), expect='table field')
    must_raise('upcut picture header changed (outside the tile data)', lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {e0: head_flip(d0)}, lz=(e0,)), fan_up), expect='outside its tile data')
    bad = bytearray(content(e0 + 1))
    bad[-3] ^= 1
    must_raise('upcut palette changed', lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {e0 + 1: bytes(bad)}, lz=(e0 + 1,)), fan_up), expect="is not the fan's bytes")
    o, s217 = bufcheck._table(built_up)[bufcheck.NEWS_ENTRY + 1]     # the headline's palette, stored plain: changed where it lies
    assert not s217 & 0x80000000
    c0 = built_up.index(b'TTLP', o, o + s217) + 24

    def news_colour(slot):
        bad = bytearray(built_up)
        bad[c0 + 2 * slot] ^= 0xFF
        return bytes(bad)
    for slot in (0, 2, 254):                     # its own slots may change, no other colour may
        assert slot not in bufcheck.NEWS_PAL_SLOTS
        must_raise('news palette colour %d changed' % slot, lambda: bufcheck.check_item_pics(news_colour(slot), fan_up),
                   expect="outside the news headline's")
    bufcheck.check_item_pics(news_colour(bufcheck.NEWS_PAL_SLOTS[0]), fan_up)
    print('  ok      news palette colour %d (a headline slot) may change' % bufcheck.NEWS_PAL_SLOTS[0])
    tb = bufcheck._table(built_up)
    bad = bytearray(built_up)
    struct.pack_into('<I', bad, e0 * 8 + 4, tb[e0][1] + 4)
    must_raise('upcut picture table size +4', lambda: bufcheck.check_item_pics(bytes(bad), fan_up), expect='table field')
    must_raise('upcut picture stream cut short', lambda: bufcheck.check_item_pics(
        slot_cut(built_up, e0, 1000), fan_up), expect='does not decode')
    bad = bytearray(d0)
    bad[:4] = b'XXXX'
    must_raise('upcut picture no longer an RGCN', lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {e0: bytes(bad)}, lz=(e0,)), fan_up), expect='has no RGCN part')
    big = bufcheck.ITEM_UPCUT_BIG
    must_raise('cg_names picture %d decoded one byte longer' % big[0], lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {big[0]: content(big[0]) + b'\0'}, lz=(big[0],)), fan_up), expect='table field')
    must_raise('cg_names picture %d header changed (outside the tile data)' % big[1], lambda: bufcheck.check_item_pics(
        cs.rebuild(built_up, {big[1]: head_flip(content(big[1]))}, lz=(big[1],)), fan_up), expect='outside its tile data')
    bad = bytearray(built_up)
    struct.pack_into('<I', bad, big[1] * 8 + 4, 0x80000000 | (bufcheck.UPCUT_FIXED_CAP + 1))
    must_raise('cg_names picture %d over the picture buffer' % big[1], lambda: bufcheck.check_item_pics(
        bytes(bad), fan_up), expect='picture buffer')
    must_raise('cg_names picture %d stream cut short' % big[0], lambda: bufcheck.check_item_pics(
        slot_cut(built_up, big[0], 1000), fan_up), expect='does not decode')
    built_lk = bufcheck.rom_file(rom, 'com/logic_keyword.bin')
    fan_lk = open(os.path.join(dumpdir, 'ds_fan', 'com', 'logic_keyword.bin'), 'rb').read()
    LK = bufcheck.LOGIC_ICON_ENTRIES
    print('  logic_keyword clean:', bufcheck.check_idcom_icons(built_lk, fan_lk, LK, 'logic_keyword.bin'))
    tlk = bufcheck._table(fan_lk)
    elk = bufcheck._extents(tlk, len(fan_lk))

    def lk_put(container, e, raw):
        a, b = elk[e]
        if len(raw) > b - a:
            raise SystemExit("test setup: %d bytes do not fit entry %d's %d" % (len(raw), e, b - a))
        out = bytearray(container)
        out[a:b] = raw + bytes(b - a - len(raw))
        return bytes(out)

    must_raise('logic_keyword file one byte longer', lambda: bufcheck.check_idcom_icons(
        built_lk + bytes(1), fan_lk, LK, 'logic_keyword.bin'), expect='the icons are written in place')
    bad = bytearray(built_lk)
    bad[elk[0][0]] ^= 1
    must_raise('logic_keyword entry 0 changed', lambda: bufcheck.check_idcom_icons(bytes(bad), fan_lk, LK, 'logic_keyword.bin'), expect="is not the fan's bytes")
    dk = lz11.decompress(built_lk[elk[82][0]:elk[82][1]])
    bad = bytearray(dk)
    bad[5] ^= 0xFF
    must_raise('logic_keyword icon 82 cell data changed', lambda: bufcheck.check_idcom_icons(
        lk_put(built_lk, 82, lz11.compress(bytes(bad))), fan_lk, LK, 'logic_keyword.bin'), expect='outside its tile data')
    must_raise('logic_keyword icon 92 stream cut short', lambda: bufcheck.check_idcom_icons(
        lk_put(built_lk, 92, built_lk[elk[92][0]:elk[92][1]][:200]), fan_lk, LK, 'logic_keyword.bin'), expect='does not decode')
    pal = built_lk[elk[83][0]:elk[83][1]]
    bad = bytearray(pal)
    bad[0x10] ^= 1
    must_raise('logic_keyword palette 83 header changed', lambda: bufcheck.check_idcom_icons(
        lk_put(built_lk, 83, bytes(bad)), fan_lk, LK, 'logic_keyword.bin'), expect='outside colours 1-15')
    s0, s1 = bufcheck._tile_span(dk, 'test')
    bad = bytearray(dk)
    for k in range(s0, s0 + 32):
        bad[k] = 0
    must_raise('logic_keyword icon 82 first tile all index 0', lambda: bufcheck.check_idcom_icons(
        lk_put(built_lk, 82, lz11.compress(bytes(bad))), fan_lk, LK, 'logic_keyword.bin'), expect='the transparent key')
    must_raise('idcom icon 327 stream is garbage', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 327, b'\x11' + bytes(40)), fan_ic), expect='stream declares')
    bad = bytearray(dec(built_ic, 327))
    bad[5] ^= 0xFF
    must_raise('idcom icon 327 cell data changed', lambda: bufcheck.check_idcom_icons(
        put(built_ic, 327, lz11.compress(bytes(bad))), fan_ic), expect='outside its tile data')
    print('n. menu button (jpn/idlocal.bin entry 357, the partner card tiles)')
    built_il = bufcheck.rom_file(rom, 'jpn/idlocal.bin')
    fan_il = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'idlocal.bin'), 'rb').read()
    print('  clean:', bufcheck.check_menu_button(built_il, fan_il))
    ci = cs.Idlocal(built_il)
    d357 = ci.blob(357)
    must_raise('entry 357 stored uncompressed form (over the fan bytes)', lambda: bufcheck.check_menu_button(
        cs.rebuild(built_il, {357: d357}), fan_il), expect="over the fan's")
    must_raise('entry 357 decoded one byte longer', lambda: bufcheck.check_menu_button(
        cs.rebuild(built_il, {357: d357 + b'\0'}, lz=(357,)), fan_il), expect='table field')
    must_raise('entry 357 header changed (outside the tile data)', lambda: bufcheck.check_menu_button(
        cs.rebuild(built_il, {357: head_flip(d357)}, lz=(357,)), fan_il), expect='outside its tile data')
    bad = bytearray(ci.blob(356))
    bad[-3] ^= 1
    must_raise('cells entry 356 changed', lambda: bufcheck.check_menu_button(
        cs.rebuild(built_il, {356: bytes(bad)}, lz=(356,)), fan_il), expect="is not the fan's bytes")
    bad = bytearray(built_il)
    tb = bufcheck._table(built_il)
    struct.pack_into('<I', bad, 357 * 8 + 4, tb[357][1] + 4)
    must_raise('entry 357 table size +4', lambda: bufcheck.check_menu_button(bytes(bad), fan_il), expect='table field')
    # the names below were set by the room names section in the leftovers track; the sections merged before this one
    # reuse some of them (ci is the menu button's idlocal there), so set them again
    built_i = bufcheck.rom_file(rom, 'jpn/idlocal.bin')
    built_c = bufcheck.rom_file(rom, 'jpn/cutobj_local.bin')
    fan_c = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'cutobj_local.bin'), 'rb').read()
    bi, ci = Idlocal(built_i), Idlocal(built_c)
    ti = bufcheck._table(built_i)
    print('p. map pieces and plans in Capcom\'s wording (jpn/idlocal.bin %s)' % ', '.join(str(e) for e in bufcheck.PLAN_IDLOCAL))
    print('  clean:', bufcheck.check_plans(built_i, fan))
    print('  fan file as it is:', bufcheck.check_plans(fan, fan))
    for e in bufcheck.PLAN_IDLOCAL:
        raw = bi.blob(e)
        keep_larger, bufcheck.PLAN_LARGER = bufcheck.PLAN_LARGER, ()
        try:
            must_raise('idlocal %d stored literal-only (bigger than the fan\'s)' % e,
                       lambda: bufcheck.check_plans(rebuild(fan, {e: raw}), fan), expect='over its bound')
        finally:
            bufcheck.PLAN_LARGER = keep_larger
        must_raise('idlocal %d decoded one byte longer' % e,
                   lambda: bufcheck.check_plans(rebuild(built_i, {e: raw + b'\0'}, lz=(e,)), fan), expect='table field')
        bad = bytearray(built_i)
        struct.pack_into('<I', bad, e * 8 + 4, ti[e][1] & 0x7FFFFFFF)
        must_raise('idlocal %d table says stored raw' % e, lambda: bufcheck.check_plans(bytes(bad), fan), expect='table field')
        bad = bytearray(built_i)
        struct.pack_into('<I', bad, e * 8 + 4, ti[e][1] + 4)
        must_raise('idlocal %d table size +4' % e, lambda: bufcheck.check_plans(bytes(bad), fan), expect='table field')
    built_u = bufcheck.rom_file(rom, 'jpn/upcut_local.bin')
    fan_u = open(os.path.join(dumpdir, 'ds_fan', 'jpn', 'upcut_local.bin'), 'rb').read()
    print('  with upcut_local, clean:', bufcheck.check_plans(built_i, fan, built_u, fan_u))
    print('  with upcut_local, the fan files as they are:', bufcheck.check_plans(fan, fan, fan_u, fan_u))
    bu, tu = Idlocal(built_u), bufcheck._table(built_u)
    for e in bufcheck.PLAN_UPCUT:
        raw = bu.blob(e)
        keep_up, bufcheck.PLAN_UP_LARGER = bufcheck.PLAN_UP_LARGER, ()
        try:
            must_raise('upcut_local %d stored literal-only (bigger than the fan\'s)' % e,
                       lambda: bufcheck.check_plans(built_i, fan, rebuild(fan_u, {e: raw}), fan_u), expect='over its bound')
        finally:
            bufcheck.PLAN_UP_LARGER = keep_up
        must_raise('upcut_local %d decoded one byte longer' % e,
                   lambda: bufcheck.check_plans(built_i, fan, rebuild(built_u, {e: raw + b'\0'}, lz=(e,)), fan_u), expect='table field')
        bad = bytearray(built_u)
        struct.pack_into('<I', bad, e * 8 + 4, tu[e][1] + 4)
        must_raise('upcut_local %d table size +4' % e, lambda: bufcheck.check_plans(built_i, fan, bytes(bad), fan_u), expect='table field')
        pal = bu.blob(e + 1)
        must_raise('upcut_local %d palette entry changed' % e, lambda: bufcheck.check_plans(
            built_i, fan, rebuild(built_u, {e + 1: pal[:-1] + bytes([pal[-1] ^ 1])}, lz=(e + 1,)), fan_u), expect="is not the fan's bytes")
    # a slot padded beyond the literal-only form (plus 3 alignment bytes) must fail for each entry that may be stored larger:
    # the bound is the slot, not the stream inside it
    def slot_len(container, e):
        return bufcheck._extents(bufcheck._table(container), len(container))[e][1] - bufcheck._extents(bufcheck._table(container), len(container))[e][0]
    for e in bufcheck.PLAN_LARGER:
        lit = rebuild(fan, {e: bi.blob(e)})
        room = (len(bi.blob(e)) + (len(bi.blob(e)) + 7) // 8 + 7) - slot_len(lit, e)
        print('  PASSED  idlocal %d literal-only slot padded to the bound (+%d): %s'
              % (e, room, bufcheck.check_plans(pad_slot(lit, e, room), fan)[('idlocal', e)]))
        must_raise_for('idlocal %d literal-only slot one byte over the bound' % e,
                       lambda: bufcheck.check_plans(pad_slot(lit, e, room + 1), fan), 'idlocal entry %d' % e)
        must_raise_for('idlocal %d slot padded by 65,536 bytes' % e,
                       lambda: bufcheck.check_plans(pad_slot(built_i, e, 65536), fan), 'idlocal entry %d' % e)
    for e in bufcheck.PLAN_UP_LARGER:
        lit = rebuild(fan_u, {e: bu.blob(e)})
        room = (len(bu.blob(e)) + (len(bu.blob(e)) + 7) // 8 + 7) - slot_len(lit, e)
        print('  PASSED  upcut_local %d literal-only slot padded to the bound (+%d): %s'
              % (e, room, bufcheck.check_plans(built_i, fan, pad_slot(lit, e, room), fan_u)[('upcut_local', e)]))
        must_raise_for('upcut_local %d literal-only slot one byte over the bound' % e,
                       lambda: bufcheck.check_plans(built_i, fan, pad_slot(lit, e, room + 1), fan_u), 'upcut_local entry %d' % e)
        must_raise_for('upcut_local %d slot padded by 65,536 bytes' % e,
                       lambda: bufcheck.check_plans(built_i, fan, pad_slot(built_u, e, 65536), fan_u), 'upcut_local entry %d' % e)
    shipped_larger = bufcheck.PLAN_LARGER
    for e in (303, 309):
        raw = bi.blob(e)
        bufcheck.PLAN_LARGER = ()
        try:
            must_raise('idlocal %d stored literal-only while not in PLAN_LARGER' % e,
                       lambda: bufcheck.check_plans(rebuild(fan, {e: raw}), fan), expect='over its bound')
            bufcheck.PLAN_LARGER = (e,) + tuple(x for x in shipped_larger if x != e)
            print('  PASSED  idlocal %d stored literal-only with PLAN_LARGER: %s'
                  % (e, bufcheck.check_plans(rebuild(fan, {e: raw}), fan)[('idlocal', e)]))
        finally:
            bufcheck.PLAN_LARGER = shipped_larger
    must_raise('idlocal one entry short', lambda: bufcheck.check_plans(
        struct.pack('<I', 8 * (len(ti) - 1)) + built_i[4:(len(ti) - 1) * 8] + built_i[len(ti) * 8:], fan), expect='entries, the fan has')
    # upcut_local entries stored bigger: allowed only for the listed ones, only literal-only at most, decoded size identical
    shipped_up = bufcheck.PLAN_UP_LARGER
    for e in (36, 48, 78):
        raw = bu.blob(e)
        bufcheck.PLAN_UP_LARGER = tuple(x for x in shipped_up if x != e)
        try:
            must_raise('upcut_local %d stored literal-only while not in PLAN_UP_LARGER' % e,
                       lambda: bufcheck.check_plans(built_i, fan, rebuild(fan_u, {e: raw}), fan_u), expect='over its bound')
            bufcheck.PLAN_UP_LARGER = shipped_up
            print('  PASSED  upcut_local %d stored literal-only with PLAN_UP_LARGER: %s'
                  % (e, bufcheck.check_plans(built_i, fan, rebuild(fan_u, {e: raw}), fan_u)[('upcut_local', e)]))
            must_raise('upcut_local %d decoded one byte longer even with PLAN_UP_LARGER' % e,
                       lambda: bufcheck.check_plans(built_i, fan, rebuild(built_u, {e: raw + b'\0'}, lz=(e,)), fan_u), expect='table field')
        finally:
            bufcheck.PLAN_UP_LARGER = shipped_up
    must_raise('upcut_local picture block exceeded', lambda: (setattr(bufcheck, 'UPCUT_BLOCK', 49199),
                                                          bufcheck.check_plans(built_i, fan, built_u, fan_u)), expect='picture block')
    bufcheck.UPCUT_BLOCK = 0x2F000
    # the Zodiac Hall sprite label (cutobj_local 12)
    print('  sprite, clean:', bufcheck.check_plan_sprites(built_c, fan_c))
    print('  sprite, the fan file as it is:', bufcheck.check_plan_sprites(fan_c, fan_c))
    rawc = ci.blob(12)
    must_raise('cutobj_local 12 stored literal-only (bigger than the fan\'s)',
               lambda: bufcheck.check_plan_sprites(rebuild(built_c, {12: rawc}), fan_c), expect="over the fan's")
    must_raise('cutobj_local 12 decoded one byte longer',
               lambda: bufcheck.check_plan_sprites(rebuild(built_c, {12: rawc + b'\0'}, lz=(12,)), fan_c), expect='table field')
    bad = bytearray(built_c)
    struct.pack_into('<I', bad, 12 * 8 + 4, tcc[12][1] + 4)
    must_raise('cutobj_local 12 table size +4', lambda: bufcheck.check_plan_sprites(bytes(bad), fan_c), expect='table field')
    oc12 = struct.unpack_from('<3I', rawc, 0)
    bad = bytearray(rawc)
    bad[oc12[0] + 0x20] ^= 1
    must_raise('cutobj_local 12 cell data changed', lambda: bufcheck.check_plan_sprites(rebuild(built_c, {12: bytes(bad)}, lz=(12,)), fan_c), expect='outside its tile data')
    bad = bytearray(rawc)
    bad[oc12[2] + 4] ^= 1
    must_raise('cutobj_local 12 tile bank header changed', lambda: bufcheck.check_plan_sprites(rebuild(built_c, {12: bytes(bad)}, lz=(12,)), fan_c), expect='outside its tile data')
    must_raise('cutobj_local 11 changed (another entry)', lambda: bufcheck.check_plan_sprites(
        rebuild(built_c, {11: ci.blob(11)[:-1] + bytes([ci.blob(11)[-1] ^ 1])}, lz=(11,)), fan_c), expect="is not the fan's bytes")
    print("q. the nurse's cap (tools/props_bust.py, NURSE_ENTRIES)")
    for cont in sorted(bufcheck.NURSE_ENTRIES):
        built_n = bufcheck.rom_file(rom, cont)
        fan_n = open(os.path.join(dumpdir, 'ds_fan', *cont.split('/')), 'rb').read()
        idcom = cont == 'com/idcom.bin'
        print('  clean %s:' % cont, bufcheck.check_nurse(cont, built_n, fan_n))
        print('  fan file as it is:', bufcheck.check_nurse(cont, fan_n, fan_n))
        # the built file's own table: com/idcom.bin may have been laid out again by the item icons (check j)
        tn = bufcheck._table(built_n)
        en = bufcheck._extents(tn, len(built_n))
        fen = bufcheck._extents(bufcheck._table(fan_n), len(fan_n))

        def nput(container, e, raw, en=en):
            a, b = en[e]
            if len(raw) > b - a:
                raise SystemExit("test setup: %d bytes do not fit entry %d's %d" % (len(raw), e, b - a))
            out = bytearray(container)
            out[a:b] = raw + bytes(b - a - len(raw))
            return bytes(out)

        if idcom:
            # check j holds the file's layout, the palettes and every other entry of com/idcom.bin
            must_raise('%s one byte longer' % cont, lambda: bufcheck.check_idcom_icons(built_n + bytes(1), fan_n),
                       expect='the last slot is')
        else:
            must_raise('%s one byte longer' % cont, lambda: bufcheck.check_nurse(cont, built_n + bytes(1), fan_n),
                       expect='written in place')
        whole = (lambda b_: bufcheck.check_idcom_icons(b_, fan_n)) if idcom else (lambda b_: bufcheck.check_nurse(cont, b_, fan_n))
        for e, pe in sorted(bufcheck.NURSE_ENTRIES[cont].items()):
            a, b = en[e]
            d = lz11.decompress(built_n[a:b])
            bad = bytearray(built_n)
            struct.pack_into('<I', bad, e * 8 + 4, tn[e][1] + 4)
            must_raise('%s %d table size field +4' % (cont, e),
                       lambda: bufcheck.check_nurse(cont, bytes(bad), fan_n), expect='table field' if idcom else 'table differs')
            must_raise('%s %d stream declares 4 more bytes than the table' % (cont, e), lambda: bufcheck.check_nurse(
                cont, nput(built_n, e, declare_plus(built_n[a:b], 4)), fan_n), expect='stream declares')
            if idcom:
                order = sorted(range(len(tn)), key=lambda k: (tn[k][0], k))
                nxt = order[order.index(e) + 1]
                bad5 = bytearray(built_n)
                struct.pack_into('<I', bad5, nxt * 8, tn[nxt][0] + 4)
                must_raise('%s %d slot 4 bytes larger than the fan\'s' % (cont, e),
                           lambda: bufcheck.check_nurse(cont, bytes(bad5), fan_n), expect='slot is')
            bad2 = bytearray(built_n)
            bad2[en[pe][0] + 0x30] ^= 1
            must_raise('%s palette %d changed' % (cont, pe), lambda: whole(bytes(bad2)),
                       expect='entry %d is not the fan\'s bytes' % pe)
            other = next(k for k in range(e + 1, len(tn)) if k not in bufcheck.NURSE_ENTRIES[cont]
                         and k not in bufcheck.ICON_ENTRIES and k not in bufcheck.ICON_ENTRIES.values()
                         and en[k][1] - en[k][0] > 8)
            bad3 = bytearray(built_n)
            bad3[en[other][0] + 8] ^= 1
            must_raise('%s %d (another entry) changed' % (cont, other), lambda: whole(bytes(bad3)),
                       expect='entry %d is not the fan\'s bytes' % other)
            lit = bytes([0x11]) + len(d).to_bytes(3, 'little') + b''.join(bytes([0]) + d[k:k + 8] for k in range(0, len(d), 8))
            must_raise('%s %d stream does not fit the fan\'s slot (literal-only, cut at the slot)' % (cont, e),
                       lambda: bufcheck.check_nurse(cont, nput(built_n, e, lit[:b - a]), fan_n), expect='does not decode')
            must_raise('%s %d decoded one byte longer (its stream declares it)' % (cont, e), lambda: bufcheck.check_nurse(
                cont, nput(built_n, e, lz11.compress(d + bytes(1))), fan_n), expect='stream declares')
            hd = bytearray(d)
            hd[0x18] ^= 1
            must_raise('%s %d cell data changed' % (cont, e), lambda: bufcheck.check_nurse(
                cont, nput(built_n, e, lz11.compress(bytes(hd))), fan_n), expect='outside its tile data')
            s0, s1 = bufcheck._tile_span(d, 'test')
            fd = lz11.decompress(fan_n[fen[e][0]:fen[e][1]])
            k = next(i for i in range(s0, s1) if fd[i] and d[i])
            hole = bytearray(d)
            hole[k] = 0
            must_raise('%s %d a drawn pixel made transparent' % (cont, e), lambda: bufcheck.check_nurse(
                cont, nput(built_n, e, lz11.compress(bytes(hole))), fan_n), expect='transparent key')
            bad4 = bytearray(built_n)
            struct.pack_into('<I', bad4, e * 8 + 4, tn[e][1] & 0x7FFFFFFF)
            must_raise('%s %d LZ flag cleared in the table' % (cont, e),
                       lambda: bufcheck.check_nurse(cont, bytes(bad4), fan_n), expect='table field' if idcom else 'table differs')
            # the LZ-flag check itself: reached only when the fan's own table lacks the flag
            must_raise('%s %d fan entry not flagged LZ11' % (cont, e),
                       lambda: bufcheck.check_nurse(cont, bytes(bad4), bytes(bad4)), expect='expected to be an LZ11 stream')
    print('s. background signs (tools/props.py, SIGN_ENTRIES)')
    for cont in sorted(bufcheck.SIGN_ENTRIES):
        built_s = bufcheck.rom_file(rom, cont)
        fan_s = open(os.path.join(dumpdir, 'ds_fan', *cont.split('/')), 'rb').read()
        print('  clean %s:' % cont, bufcheck.check_signs(cont, built_s, fan_s))
        print('  fan file as it is:', bufcheck.check_signs(cont, fan_s, fan_s))
        rebuilt = cont in bufcheck.SIGN_REBUILT
        ts = bufcheck._table(built_s if rebuilt else fan_s)
        es = bufcheck._extents(ts, len(built_s if rebuilt else fan_s))

        def sput(container, e, raw, es=es):
            a, b = es[e]
            if len(raw) > b - a:
                raise SystemExit("test setup: %d bytes do not fit entry %d's %d" % (len(raw), e, b - a))
            out = bytearray(container)
            out[a:b] = raw + bytes(b - a - len(raw))
            return bytes(out)

        if not rebuilt:
            must_raise('%s one byte longer' % cont, lambda: bufcheck.check_signs(cont, built_s + bytes(1), fan_s),
                       expect='written in place')
        for e, pe in sorted(bufcheck.SIGN_ENTRIES[cont].items()):
            a, b = es[e]
            d = lz11.decompress(built_s[a:b])
            bad = bytearray(built_s)
            struct.pack_into('<I', bad, e * 8 + 4, ts[e][1] + 4)
            must_raise('%s %d table size field +4' % (cont, e), lambda: bufcheck.check_signs(cont, bytes(bad), fan_s),
                       expect='table field' if rebuilt else 'table differs')
            must_raise('%s %d stream declares 4 more bytes than the table' % (cont, e), lambda: bufcheck.check_signs(
                cont, sput(built_s, e, declare_plus(built_s[a:b], 4)), fan_s), expect='stream declares')
            if rebuilt:
                # the next entry's offset moved one word down: the sign's slot is no longer the fan's size
                order = sorted(range(len(ts)), key=lambda k: ts[k][0])
                nxt = order[order.index(e) + 1]
                bad5 = bytearray(built_s)
                struct.pack_into('<I', bad5, nxt * 8, ts[nxt][0] + 4)
                must_raise('%s %d slot 4 bytes larger than the fan\'s' % (cont, e),
                           lambda: bufcheck.check_signs(cont, bytes(bad5), fan_s), expect='slot is')
            else:
                bad2 = bytearray(built_s)
                bad2[es[pe][0] + 0x30] ^= 1
                must_raise('%s palette %d changed' % (cont, pe), lambda: bufcheck.check_signs(cont, bytes(bad2), fan_s),
                           expect='entry %d is not the fan\'s bytes' % pe)
                other = e + 2 if e + 2 not in bufcheck.SIGN_ENTRIES[cont] else e + 4
                bad3 = bytearray(built_s)
                bad3[es[other][0] + 8] ^= 1
                must_raise('%s %d (another entry) changed' % (cont, other), lambda: bufcheck.check_signs(cont, bytes(bad3), fan_s),
                           expect='entry %d is not the fan\'s bytes' % other)
            lit = lz11.compress_literal(d) if hasattr(lz11, 'compress_literal') else None
            if lit is None:
                lit = bytes([0x11]) + len(d).to_bytes(3, 'little') + b''.join(bytes([0]) + d[k:k + 8] for k in range(0, len(d), 8))
            must_raise('%s %d stream does not fit the fan\'s slot (literal-only, cut at the slot)' % (cont, e),
                       lambda: bufcheck.check_signs(cont, sput(built_s, e, lit[:b - a]), fan_s), expect='does not decode')
            must_raise('%s %d decoded one byte longer (its stream declares it)' % (cont, e), lambda: bufcheck.check_signs(
                cont, sput(built_s, e, lz11.compress_exact(d + bytes(1))), fan_s), expect='stream declares')
            hd = bytearray(d)
            hd[0x18] ^= 1
            must_raise('%s %d RGCN header changed' % (cont, e), lambda: bufcheck.check_signs(
                cont, sput(built_s, e, lz11.compress_exact(bytes(hd))), fan_s), expect='outside its pixel data')
            bad4 = bytearray(built_s)
            struct.pack_into('<I', bad4, e * 8 + 4, ts[e][1] & 0x7FFFFFFF)
            must_raise('%s %d LZ flag cleared in the table' % (cont, e), lambda: bufcheck.check_signs(cont, bytes(bad4), fan_s),
                       expect='table field' if rebuilt else 'table differs')
            if not rebuilt:
                must_raise('%s %d fan entry not flagged LZ11' % (cont, e),
                           lambda: bufcheck.check_signs(cont, bytes(bad4), bytes(bad4)), expect='expected to be an LZ11 stream')
    print('t. location-card boxes ({E101}<FFFF> closed straight away by {E102}, issue 6)')
    ents_t = bufcheck.spt_entries(spt)
    n_cards, n_bad = bufcheck.check_card_boxes(ents_t)
    if n_bad or n_cards < 1000:
        raise SystemExit('FAILED: clean build reports %d card boxes, %d closed straight away' % (n_cards, n_bad))
    print('  clean build: %d {E101}<FFFF> boxes, %d closed straight away' % (n_cards, n_bad))
    hit = None
    for ti in sorted(ents_t):
        if not bufcheck._is_spt(ents_t[ti]):
            continue
        for tr, _a, _ln, tu in all_strings(ents_t[ti], ds=True):
            for tk in range(len(tu) - 3):
                if tu[tk] == 0xE101 and tu[tk + 1] == 0xFFFF and tu[tk + 3] != 0xE102:
                    hit = (ti, tr, tk)
                    break
            if hit:
                break
        if hit:
            break
    ti, tr, tk = hit
    must_raise('entry %d row %d: {E102} put straight after {E101}<FFFF>' % (ti, tr), lambda: bufcheck.check_blobs(
        swap_entry(spt, ti, replace_row(ents_t[ti], tr, lambda u: u[:tk + 3] + [0xE102] + u[tk + 3:])), idl, cut, fan),
        expect='closed straight away by {E102}')
    test_finished_rom(rom, dumpdir)
    print('all negative tests raised, boundary cases passed')


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
