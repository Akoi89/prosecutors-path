"""check_packed: every packed archive entry must be LZ11 (type byte 0x11) and its 4-byte header size must equal the
size in the archive table. The picture decoder guard (arm9_guard.py) makes the game's loader take the size
from the table and skip the type check, so a packed entry of any other kind would be decoded wrongly.
Run on its own:  python tools/check_packed.py <rom.nds>
Exit 0 = all fine, 1 = a violation, 2 = nothing checked."""
import struct, sys


def _files(d):
    fnt = struct.unpack_from('<I', d, 0x40)[0]
    fat = struct.unpack_from('<I', d, 0x48)[0]
    out = {}

    def ents(dirid):
        suboff, firstid, _parent = struct.unpack_from('<IHH', d, fnt + (dirid & 0xFFF) * 8)
        p = fnt + suboff
        fid = firstid
        res = []
        while True:
            t = d[p]
            p += 1
            if t == 0:
                break
            ln = t & 0x7F
            name = d[p:p + ln].decode('shift_jis', 'replace')
            p += ln
            if t & 0x80:
                res.append(('D', name, struct.unpack_from('<H', d, p)[0]))
                p += 2
            else:
                res.append(('F', name, fid))
                fid += 1
        return res

    def walk(dirid, pre):
        for t, name, i in ents(dirid):
            if t == 'D':
                walk(i, pre + name + '/')
            else:
                s, e = struct.unpack_from('<II', d, fat + i * 8)
                out[pre + name] = (s, e)

    walk(0xF000, '')
    return out


def table(b):
    if len(b) < 8:
        return None
    n0 = struct.unpack_from('<I', b, 0)[0]
    if n0 % 8 or n0 > 0x20000 or n0 >= len(b) or n0 == 0:
        return None
    return [struct.unpack_from('<II', b, i * 8) for i in range(n0 // 8)]


def run(rom, log=print):
    d = open(rom, 'rb').read() if isinstance(rom, str) else bytes(rom)
    bad = []
    n = 0
    arch = 0
    for name, (s, e) in sorted(_files(d).items()):
        if not name.endswith('.bin'):
            continue
        f = d[s:e]
        t = table(f)
        if not t:
            if not name.endswith('serial.bin'):      # the one .bin that is not an archive
                bad.append((name, -1, 'table not readable'))
            continue
        arch += 1
        ents = t[:-1] if t[-1][1] == 0 else t
        for i, (o, sz) in enumerate(ents):
            if not sz >> 31:
                continue
            n += 1
            if o + 4 > len(f):
                bad.append((name, i, 'header past end of file'))
                continue
            h = struct.unpack_from('<I', f, o)[0]
            if h & 0xFF != 0x11:
                bad.append((name, i, 'type byte %02X, not 11' % (h & 0xFF)))
            elif h >> 8 != sz & 0x7FFFFFFF:
                bad.append((name, i, 'header size %X, table size %X' % (h >> 8, sz & 0x7FFFFFFF)))
    msg = 'packed archive entries: %d in %d archives, %d violations' % (n, arch, len(bad))
    log(msg)
    for b in bad[:20]:
        log('  %s entry %d: %s' % b)
    if n == 0:
        raise SystemExit('check_packed: found no packed entries; the check cannot say anything')
    return n, bad


if __name__ == '__main__':
    n, bad = run(sys.argv[1])
    sys.exit(1 if bad else 0)
