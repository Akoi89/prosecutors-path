"""arm9_guard: the game's LZ11 picture decoders stop at the size they were given.

The last step of a build that touches the ROM. It is a safeguard: a picture that arrives damaged from the card can no longer
be unpacked past the end of its memory block by these decoders. It is not a proven fix for any reported crash, and damaged
archive tables and the decoders that write straight to VRAM are not covered.

What it changes (all the same size, nothing moves; image addresses in the decompressed ARM9, base 0x02000000,
the ITCM block 0x01FF8000 is copied from image offset 0x741C0):
  1. Streaming LZ11 decoder, 01FF85A0 sub r4,r4,#1 -> subs; 01FF85AC subs r7,r7,#1 -> subsne.
     The match copy now stops when the declared output size is used up (it had no limit).
  2. Whole-file LZ11 decoder, six words from 0202BE2C: same idea, r2 counts the room left.
  3. Both loaders take the output size from the archive's own table entry (object+0x94, the same number
     that sized the heap block) instead of the 4-byte stream header that a bad card read can damage.
     01FF82B4 / 01FF8404. Valid because every packed entry is type 0x11 with header size = table size
     (check_packed.py, run by the build before this step).
It does NOT touch the VRAM decoders (01FF8608, 0202BE5C).

The ARM9 in the ROM is BLZ packed. The decompressed image is patched, packed again and
written back into the SAME number of bytes (spare room goes in the header-length byte, filled with 0xFF, as the
original packer's own 3 filler bytes), so the ROM header, module parameters, secure area and CRCs stay as they were.
"""
import struct

class GuardError(Exception):
    pass


BASE = 0x02000000
ITCM_BASE = 0x01FF8000
ITCM_IMG = 0x741C0          # image offset the ITCM block is copied from (module params autoload_start - BASE)


def img_off(addr):
    """Address in the running game -> offset in the decompressed ARM9 image."""
    if addr >= BASE:
        return addr - BASE
    if ITCM_BASE <= addr < ITCM_BASE + 0x8000:
        return ITCM_IMG + addr - ITCM_BASE
    raise ValueError('address %08X not in the image' % addr)


# the six whole-file words, built from the originals (see build_patch)
WHOLE = 0x0202BE2C
WHOLE_ORIG = [0xE0422003, 0xE7515000 | 0x0C, 0xE1415095, 0xE2811001, 0xE2533001, 0xCAFFFFFA]
# 3: loader size from the table
LD1 = 0x01FF82B4
LD1_ORIG = [0xE1A00007, 0xFA0023F4, 0xE3500010, 0x0A000004, 0xE3500020]
LD1_NEW = [0xE5960094, 0xE1A00400, 0xE3800011, 0xE58D0000, 0xEA000003]
LD2 = 0x01FF8404
LD2_ORIG = [0xE1A00004, 0xFA0023A0, 0xE3500010, 0x0A000004, 0xE3500020]
LD2_NEW = [0xE5970094, 0xE1A00400, 0xE3800011, 0xE5840000, 0xEA000003]


def build_patch():
    """List of (address, original word, new word, note)."""
    p = [
        (0x01FF85A0, 0xE2444001, 0xE2544001, 'stream: sub r4,r4,#1 -> subs r4,r4,#1'),
        (0x01FF85AC, 0xE2577001, 0x12577001, 'stream: subs r7,r7,#1 -> subsne r7,r7,#1'),
    ]
    w = WHOLE_ORIG
    # ldrb r5,[r1,-ip]; swpb r5,r5,[r1]; add r1,r1,#1; subs r2,r2,#1; subsne r3,r3,#1; bgt 0202BE2C
    neww = [w[1], w[2], w[3], 0xE2522001, 0x12533001, 0xCA000000 | ((-7) & 0xFFFFFF)]
    for i in range(6):
        p.append((WHOLE + 4 * i, w[i], neww[i], 'whole file decoder word %d' % i))
    for base, o, n in ((LD1, LD1_ORIG, LD1_NEW), (LD2, LD2_ORIG, LD2_NEW)):
        for i in range(5):
            p.append((base + 4 * i, o[i], n[i], 'loader size from table'))
    return p


# ---------------------------------------------------------------- BLZ (backward LZ77, the SDK's arm9 packing)

def blz_decode(a):
    """a = packed ARM9 bytes (module end). Returns (image, raw_prefix_len, hdr_len, enc_len)."""
    total = len(a)
    x, inc = struct.unpack_from('<II', a, total - 8)
    hdr_len, enc_len = x >> 24, x & 0xFFFFFF
    raw = total - enc_len
    out = bytearray(a[:raw]) + bytearray(enc_len + inc)
    src = total - hdr_len
    dst = total + inc
    stop = raw
    while src > stop:
        src -= 1
        flags = a[src]
        for _ in range(8):
            if src <= stop:
                break
            if flags & 0x80:
                src -= 2
                b1, b0 = a[src + 1], a[src]   # first read (higher address) = b1
                ln = (b1 >> 4) + 3
                disp = (((b1 & 0xF) << 8) | b0) + 3
                for _ in range(ln):
                    dst -= 1
                    out[dst] = out[dst + disp]
            else:
                src -= 1
                dst -= 1
                out[dst] = a[src]
            flags = (flags << 1) & 0xFF
    if dst != raw:
        raise ValueError('BLZ decode ended at %X, expected %X' % (dst, raw))
    return bytes(out), raw, hdr_len, enc_len


def _parse(rev, n):
    """Optimal parse of rev (data in decode order) -> token list [(0,None)|(1,(len,disp))], minimising bytes.
    cost model: literal 1 byte, match 2 bytes, plus 1 flag byte per 8 tokens (exact cost is settled by the
    caller from the token count; the DP minimises 1*lit + 2*match + (lit+match)/8 approximately by trying
    both and keeping the shortest real result)."""
    INF = 1 << 60
    best = [INF] * (n + 1)
    choice = [None] * (n + 1)
    best[0] = 0.0
    # candidate matches: for each position, longest match (and shorter lengths are always possible)
    from collections import defaultdict
    heads = defaultdict(list)
    maxlen = [0] * n
    mdisp = [0] * n
    for i in range(n):
        if i >= 3:
            key = bytes(rev[i:i + 3])
            L = heads.get(key, [])
            bl, bd = 0, 0
            for j in reversed(L):
                d = i - j
                if d > 0x1002:
                    break
                if d < 3:
                    continue
                k = 0
                while k < 18 and i + k < n and rev[j + k] == rev[i + k]:
                    k += 1
                if k > bl:
                    bl, bd = k, d
                    if k == 18:
                        break
            maxlen[i], mdisp[i] = bl, bd
        if i + 3 <= n:
            heads[bytes(rev[i:i + 3])].append(i)
    # DP on forward positions; cost per token = bytes + 1/8 flag
    for i in range(n):
        c = best[i]
        if c >= INF:
            continue
        v = c + 1 + 0.125
        if v < best[i + 1]:
            best[i + 1] = v
            choice[i + 1] = (i, 0, 0)
        ml = maxlen[i]
        for k in range(3, ml + 1):
            v = c + 2 + 0.125
            if v < best[i + k]:
                best[i + k] = v
                choice[i + k] = (i, k, mdisp[i])
    toks = []
    p = n
    while p > 0:
        i, k, d = choice[p]
        toks.append((0, None) if k == 0 else (1, (k, d)))
        p = i
    toks.reverse()
    return toks


def blz_encode(image, raw, total):
    """Pack image[raw:] backwards. Result is exactly `total - raw` bytes of compressed region plus the
    returned header fields, laid out like the original; returns (packed_bytes_for_whole_arm9, hdr_len, enc_len, stream length).
    The raw prefix is image[:raw]. Spare room becomes filler (0xFF) before the 8 footer bytes, counted in hdr_len."""
    n = len(image) - raw
    rev = bytes(reversed(image[raw:]))     # decode order: first byte decoded = last byte of image
    toks = _parse(rev, n)
    enc_len = total - raw
    # The optimal parse is shorter than the original packer's. The length byte of the footer is one byte, so the
    # filler can be 3 bytes at most (footer length byte 8..11): give the room back by turning the shortest matches into literals,
    # so the packed ARM9 has exactly the old size and no header field has to move.
    def _size(t):
        return len(t) + sum(1 for m, _ in t if m) + (len(t) + 7) // 8
    # The footer's length byte is read by other tools as 8..11 (CUE blz, this project's fontwidths._blz_decode), as in the
    # original ARM9 (11). So the stream must end 8..11 bytes before the end of the region: lo <= size <= hi.
    lo, hi = enc_len - 11, enc_len - 8
    def _build(ex):
        nt = []
        for i, t in enumerate(toks):
            if i in ex:
                nt += [(0, None)] * t[1][0]
            else:
                nt.append(t)
        return nt
    matches = sorted((i for i, (m, v) in enumerate(toks) if m), key=lambda i: (toks[i][1][0], i))
    if _size(toks) > hi:
        raise ValueError('optimal parse already larger than the room')
    expand = set()
    pending = list(matches)
    n_tok, n_mat = len(toks), len(matches)

    def size_with(extra_tok, extra_mat):
        nt = n_tok + extra_tok
        return nt + (n_mat - extra_mat) + (nt + 7) // 8
    d_tok = d_mat = 0                           # expanding a match of length ln: ln-1 more tokens, one match fewer
    cur = size_with(0, 0)
    # coarse: expand the shortest matches until about 60 bytes short of the window
    while pending and cur < lo - 60:
        i = pending.pop(0)
        expand.add(i)
        d_tok += toks[i][1][0] - 1
        d_mat += 1
        cur = size_with(d_tok, d_mat)
    # fine: one match at a time, preferring one that lands inside the window
    while cur < lo:
        if not pending:
            raise ValueError('cannot reach the size window')
        landed = None
        for i in pending[:400]:
            sz = size_with(d_tok + toks[i][1][0] - 1, d_mat + 1)
            if lo <= sz <= hi:
                landed = i
                break
        i = landed if landed is not None else pending[0]
        pending.remove(i)
        expand.add(i)
        d_tok += toks[i][1][0] - 1
        d_mat += 1
        cur = size_with(d_tok, d_mat)
    if cur > hi:
        raise ValueError('size window overshot: %d > %d' % (cur, hi))
    toks = _build(expand)
    body = bytearray()                      # in decode order (first byte read first)
    pos = 0
    i = 0
    while i < len(toks):
        grp = toks[i:i + 8]
        flag = 0
        data = bytearray()
        for bi, (m, v) in enumerate(grp):
            if m:
                flag |= 0x80 >> bi
                k, d = v
                d -= 3
                data.append(((k - 3) << 4) | (d >> 8))   # read first (higher address)
                data.append(d & 0xFF)
                pos += k
            else:
                data.append(rev[pos])
                pos += 1
        body.append(flag)
        body += data
        i += 8
    assert pos == n
    enc_len = total - raw
    # memory layout of the compressed region [raw, total): reversed body at its low end ... then filler, footer
    stream = bytes(reversed(body))
    hdr_len = enc_len - len(stream)
    if not 8 <= hdr_len <= 11:
        raise ValueError('footer length byte %d is outside 8..11' % hdr_len)
    filler = b'\xFF' * (hdr_len - 8)
    packed = bytearray(image[:raw]) + stream + filler
    packed += struct.pack('<II', (hdr_len << 24) | enc_len, len(image) - total)
    assert len(packed) == total
    return bytes(packed), hdr_len, enc_len, len(stream)


# ---------------------------------------------------------------- ROM side

def read_arm9(rom):
    off, size = struct.unpack_from('<I', rom, 0x20)[0], struct.unpack_from('<I', rom, 0x2C)[0]
    return off, size


def apply_rom(rom, log=print):
    """rom = bytearray of a built GK2 ROM. Patches the ARM9 in place (same length). Returns a report dict."""
    import bufcheck
    off, size = read_arm9(rom)
    a = bytes(rom[off:off + size])
    image, raw, hdr_len, enc_len = blz_decode(a)
    img = bytearray(image)
    patches = build_patch()
    for addr, old, new, note in patches:
        o = img_off(addr)
        cur = struct.unpack_from('<I', img, o)[0]
        if cur != old:
            raise GuardError('arm9 guard: word at %08X is %08X, expected %08X (%s). This is not the ARM9 of the AAI2 Final v2 ROM; '
                             'nothing was changed.' % (addr, cur, old, note))
    for addr, old, new, note in patches:
        struct.pack_into('<I', img, img_off(addr), new)
    diff = [i for i in range(len(img)) if img[i] != image[i]]
    words = sorted(set(i & ~3 for i in diff))
    expect = sorted(img_off(p[0]) for p in patches if p[1] != p[2])
    if words != expect:
        raise GuardError('arm9 guard: image differs in %d words, expected %d' % (len(words), len(expect)))
    packed, hdr2, enc2, slen = blz_encode(bytes(img), raw, size)
    chk = blz_decode(packed)[0]
    if chk != bytes(img):
        raise GuardError('arm9 guard: packed ARM9 does not decode back to the patched image')
    if bufcheck.unpack_in_place(packed) != bytes(img):      # the console unpacks over the packed bytes
        raise GuardError('arm9 guard: packed ARM9 does not unpack over its own bytes')
    rom[off:off + size] = packed
    return {'words_changed': len(words), 'image_bytes_changed': len(diff), 'packed_stream': slen, 'packed_room': enc_len,
            'hdr_len': hdr2, 'arm9_size': size}


def apply_file(path, any_rom=False, log=print):
    """Guard the ROM at path. -> True when it was changed. --any-rom: a ROM it does not fit is left as it is."""
    import check_packed
    try:
        n, bad = check_packed.run(path, log=lambda s: None)
        if bad:
            raise GuardError('packed archive entries that are not LZ11 or whose header size differs from the table: '
                             + '; '.join('%s entry %d (%s)' % x for x in bad[:5]))
        with open(path, 'rb') as f:
            rom = bytearray(f.read())
        rep = apply_rom(rom)
    except (Exception, SystemExit) as e:
        if not any_rom:
            if isinstance(e, Exception) and not isinstance(e, (OSError, GuardError)):
                raise GuardError('arm9 guard: the ROM\'s code or one of its archives is damaged (%s: %s)' % (type(e).__name__, e)) from e
            raise
        log('picture decoder guard: NOT applied, --any-rom given (%s: %s)' % (type(e).__name__, e))
        return False
    with open(path, 'wb') as f:
        f.write(rom)
    log('picture decoder guard: %d words of the ARM9 changed, same size; %d packed entries checked' % (rep['words_changed'], n))
    return True
