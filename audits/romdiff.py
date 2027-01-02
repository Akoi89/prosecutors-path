# -*- coding: utf-8 -*-
"""Which files differ between two built ROMs?

The release flow has always done this read-back by hand ("read back against
1.8.5, one file changes, the script") and there was no tool for it. This walks
both ROMs' filename tables and compares every file by content, so a change that
was meant to touch one file can be shown to touch exactly that one.

    python audits/romdiff.py <old.nds> <new.nds>

Reports files that differ, that only one side has, and the count that match. The
program code is compared as well: the whole of arm9 and arm7 (sizes from the
header), the arm9 as it is stored and the 12 bytes after it, their load and entry addresses, and every overlay, decompressed where compressed. Exit 1 when any code
differs, except an arm9 that is the old one with the picture decoder guard (tools/arm9_guard.py) and nothing else; 2 when a ROM cannot be read, is cut short, or the second one holds the fan script
(it is the build, the first is what it is compared with). A file that differs is information, not a
failure: a build is meant to change files.
Reads only; writes nothing.

SCOPE - what this does NOT look at: whether a changed file changed as intended,
the banner, and the header beyond saying that it differs.
"""
import hashlib
import os as _os
import struct
import sys

sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import bufcheck                                               # noqa: E402
import fontwidths                                             # noqa: E402

OVERLAYS = 46                 # floor: overlays in the fan ROM


def files(rom):
    """{path: (offset, end)} for every file in the ROM's filesystem."""
    fnt = struct.unpack_from('<I', rom, 0x40)[0]
    fat = struct.unpack_from('<I', rom, 0x48)[0]
    out = {}

    def walk(dirid, prefix=''):
        off = fnt + (dirid & 0xFFF) * 8
        suboff, firstid, _ = struct.unpack_from('<IHH', rom, off)
        p = fnt + suboff
        fid = firstid
        while True:
            t = rom[p]
            p += 1
            if t == 0:
                return
            ln = t & 0x7F
            name = rom[p:p + ln].decode('shift_jis', 'replace')
            p += ln
            if t & 0x80:
                sub = struct.unpack_from('<H', rom, p)[0]
                p += 2
                walk(sub, prefix + name + '/')
            else:
                a, b = struct.unpack_from('<II', rom, fat + fid * 8)
                out[prefix + name] = (a, b)
                fid += 1

    walk(0xF000)
    return out


def unpacked(blob, what):
    out = fontwidths._blz_decode(blob)
    if out is None:
        A.cannot('cannot decompress %s' % what)
    return out


def code(rom, path):
    """{name: bytes} of every piece of program code."""
    off9, size9 = struct.unpack_from('<I', rom, 0x20)[0], struct.unpack_from('<I', rom, 0x2C)[0]
    off7, size7 = struct.unpack_from('<I', rom, 0x30)[0], struct.unpack_from('<I', rom, 0x3C)[0]
    out = {'arm9': unpacked(rom[off9:off9 + size9], 'arm9 of ' + path), 'arm7': rom[off7:off7 + size7]}
    # the packed bytes count too: the console unpacks them in place, and the 12 bytes after them belong to the arm9
    out['arm9 as stored'], out['bytes after the arm9'] = rom[off9:off9 + size9], bufcheck.arm9_tail(rom)
    # where each program is loaded and entered
    out['arm9 addresses'], out['arm7 addresses'] = rom[0x24:0x2C], rom[0x34:0x3C]
    fat = struct.unpack_from('<I', rom, 0x48)[0]
    for name, field in (('overlay', 0x50), ('arm7 overlay', 0x58)):
        table, size = struct.unpack_from('<II', rom, field)
        for k in range(size // 32):
            row = struct.unpack_from('<8I', rom, table + 32 * k)
            a, b = struct.unpack_from('<II', rom, fat + 8 * row[6])
            blob = rom[a:b]
            if row[7] >> 24 & 1:
                blob = unpacked(blob, '%s %d of %s' % (name, row[0], path))
            out['%s %d' % (name, row[0])] = blob
    return out


def complete(rom, path):
    """Refuse a cut ROM: every file of the table has to lie inside what is there."""
    fat, size = struct.unpack_from('<II', rom, 0x48)
    used = struct.unpack_from('<I', rom, 0x80)[0]
    if fat + size > len(rom) or used > len(rom):
        A.cannot('%s is cut short (%d bytes, the header says %d are used)' % (path, len(rom), used))
    for k in range(size // 8):
        a, b = struct.unpack_from('<II', rom, fat + 8 * k)
        if not a <= b <= len(rom):
            A.cannot('%s is cut short or damaged: file %d lies outside it' % (path, k))


def main():
    if len(sys.argv) != 3:
        A.cannot(__doc__)
    pa, pb = sys.argv[1], sys.argv[2]
    ra = A.read(pa)
    rb = A.read(pb)
    complete(ra, pa)
    complete(rb, pb)
    A.not_fan(A.file_of(rb, 'jpn/spt.bin', pb), pb)
    fa, fb = files(ra), files(rb)
    only_a = sorted(set(fa) - set(fb))
    only_b = sorted(set(fb) - set(fa))
    same = diff = 0
    changed = []
    for k in sorted(set(fa) & set(fb)):
        a0, a1 = fa[k]
        b0, b1 = fb[k]
        one, two = ra[a0:a1], rb[b0:b1]
        if one == two:
            same += 1
        else:
            diff += 1
            changed.append((k, len(one), len(two),
                            hashlib.sha256(one).hexdigest()[:12],
                            hashlib.sha256(two).hexdigest()[:12]))
    print('%s  ->  %s' % (pa, pb))
    print('files: %d both, %d identical, %d DIFFER' % (len(set(fa) & set(fb)), same, diff))
    if only_a:
        print('only in old (%d): %s' % (len(only_a), only_a[:10]))
    if only_b:
        print('only in new (%d): %s' % (len(only_b), only_b[:10]))
    for k, la, lb, ha, hb in changed:
        print('  DIFFER %-34s %8d -> %-8d  %s -> %s' % (k, la, lb, ha, hb))
    ca, cb = code(ra, pa), code(rb, pb)
    changed_code = []
    for name in sorted(set(ca) | set(cb)):
        if ca.get(name) != cb.get(name):
            changed_code.append(name)
    if 'arm9' in changed_code:
        try:
            bufcheck.check_guard(bufcheck.code_parts(rb)[0], bufcheck.code_parts(ra)[0])
            changed_code = [n for n in changed_code if n not in ('arm9', 'arm9 as stored')]
            print('  arm9: the old one with the picture decoder guard (%d words) and nothing else' % len(bufcheck.GUARD_WORDS))
        except bufcheck.BufCheckError as e:
            print('  arm9: %s' % e)
    print('  header %s' % ('identical' if ra[:0x200] == rb[:0x200] else 'DIFFERS (information)'))
    A.compared('overlays', min(sum(n.startswith('overlay') for n in c) for c in (ca, cb)), OVERLAYS)
    print('code pieces that differ: %d of %d' % (len(changed_code), len(set(ca) | set(cb))))
    for name in changed_code:
        print('BAD %s differs' % name)
    return 1 if changed_code else 0


if __name__ == '__main__':
    A.guard(main)
