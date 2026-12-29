# -*- coding: utf-8 -*-
"""Does every {E187} choice-menu argument resolve on the DS?

{E187} builds one button of an answer menu: {E187} <strip id> <target string>.
The built spt.bin copies both arguments verbatim from the official Collection script
(tools/dstext.py:454-457 appends argument units unchanged - there is no remap
anywhere in the toolchain). Two different faults share that one root cause
(root cause notes kept in the private work repo):

  * the strip id is sometimes a Collection-only value past the DS's own block -
    argument 170 lands on idlocal 533, a 192-byte RLCN palette, not a sprite,
    and rig-proven freezes the game with the prompt up and no buttons
    (DS[58] str 2);
  * the target string index is shifted by one wherever region_align re-lays an
    entry, because inject.py's {E081}-index rewrite (inject.py:217-232) does
    not do the same for {E187}'s second argument.

Four checks per {E187} occurrence in the BUILT ROM:
  1. the strip the operand names must be a sprite bundle in jpn/idlocal.bin.
     The engine does not add 363 to the operand: it reads the strip from a
     table in arm9 (0x02062418, 163 rows of 4 bytes, one per operand), so the operand is looked
     up there, in the ROM's own arm9.
  2. target_string must be less than the entry's own string count.
  3. the string must carry as many {E187}s as the fan's, and BOTH arguments must
     equal the fan's.
  4. tools/select_strips.json letters each strip once, so the words painted on a
     strip must be the words every row using it wants. The fan sometimes points
     a button at another strip than the Japanese script does; there the strip's
     Capcom text id must be the one of the JAPANESE row's strip.

    python audits\\audit_choicearg.py [built.nds [fan spt.bin or fan.nds]] [--strips select_strips.json]

SCOPE - what this does NOT look at:
  * Only {E187}; audit_indexargs.py covers the other index arguments.
  * The classifier tells a sprite bundle from a palette by its first u32 (12,
    measured) and the RLCN tag. It does not decode the picture: a strip that is
    blank, damaged, or lettered with the wrong words under the right id is not
    seen, nor are two strip pictures exchanged.
  * Check 4 compares the fan against the Japanese script (dump/ds_jp). Where the
    two agree, a wrong id in select_strips.json is not seen.
"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import auditlib as A                                          # noqa: E402

import difflib
import json
import struct

import fontwidths                                             # noqa: E402
from choice_strips import Idlocal, PALETTE_ENTRY              # noqa: E402

CODE = 0xE187
TABLE_RAM, TABLE_ROWS, RAM_BASE = 0x02062418, 163, 0x02000000
FAN_E187 = 164                # floor: {E187}s in the fan script

# (entry) -> why the Japanese and fan answer lists do not line up one to one
ACCEPTED_UNALIGNED = {
    93: 'the Japanese entry keeps three answers of cut content that the fan and Capcom do not have',
}
# (fan strip, Japanese strip) -> why different text ids are right
ACCEPTED_STRIPS = {}


def strip_table(rom):
    off, size = struct.unpack_from('<I', rom, 0x20)[0], struct.unpack_from('<I', rom, 0x2C)[0]
    arm9 = fontwidths._blz_decode(rom[off:off + size])
    start = TABLE_RAM - RAM_BASE
    if arm9 is None or len(arm9) < start + 4 * TABLE_ROWS:
        A.cannot('cannot read the answer strip table from arm9')
    rows = [struct.unpack_from('<HH', arm9, start + 4 * k) for k in range(TABLE_ROWS)]
    if any(r[1] != 0x6002 for r in rows):
        A.cannot('arm9 at %08X does not hold the answer strip table' % TABLE_RAM)
    return [r[0] for r in rows]          # indexed by the operand itself


def strip_kind(idl, idx):
    if idx < 0 or idx >= idl.n:
        return 'out of range'
    if idx in (PALETTE_ENTRY['long'], PALETTE_ENTRY['short']):
        return 'palette'
    b = idl.blob(idx)
    if b[:4] == b'RLCN':
        return 'palette'
    if len(b) >= 4 and struct.unpack_from('<I', b, 0)[0] == 12:
        return 'sprite'
    return 'unrecognized'


def answers(strings):
    """[(string, operand, target)] for every {E187} of an entry, in order."""
    return [(j, a[0], a[1] if len(a) > 1 else None)
            for j, u in enumerate(strings) for _, v, a in A.commands(u) if v == CODE and a]


def main():
    argv = _sys.argv[1:]
    strips = _os.path.join(A.REPO, 'tools', 'select_strips.json')
    if '--strips' in argv:
        k = argv.index('--strips')
        if k + 1 >= len(argv):
            A.cannot('--strips needs a file')
        strips = argv[k + 1]
        del argv[k:k + 2]
    s = A.load(argv[0] if argv else None, argv[1] if len(argv) > 1 else None)
    try:
        want = {int(k): v.get('twin') or v.get('id') for k, v in json.loads(A.read(strips).decode('utf-8'))['strips'].items()}
    except (ValueError, KeyError, TypeError) as ex:
        A.cannot('cannot read %s: %s' % (strips, ex))
    idl = Idlocal(A.file_of(s.rom, 'jpn/idlocal.bin', s.path))
    table = strip_table(s.rom)
    strip_of = lambda op: table[op] if 1 <= op < len(table) else -1
    jp = A.container(A.read(_os.path.join(A.REPO, 'dump', 'ds_jp', 'jpn', 'spt.bin')), 'Japanese spt.bin')

    checked = fan_total = paired = 0
    hits = []
    for i, strs in sorted(s.ours.items()):
        fan = s.fan[i]
        for j, u in enumerate(strs):
            mine = [(a[0], a[1]) for _, v, a in A.commands(u) if v == CODE and len(a) > 1]
            theirs = [(a[0], a[1]) for _, v, a in A.commands(fan[j]) if v == CODE and len(a) > 1]
            fan_total += len(theirs)
            if len(mine) != len(theirs):
                hits.append((i, j, '%d answer(s), the fan has %d' % (len(mine), len(theirs))))
            for k, (op, target) in enumerate(mine):
                checked += 1
                kind = strip_kind(idl, strip_of(op))
                if kind != 'sprite':
                    hits.append((i, j, 'operand %d is strip %d (%s)' % (op, strip_of(op), kind)))
                if target >= len(strs):
                    hits.append((i, j, 'target %d, the entry has %d strings' % (target, len(strs))))
                if len(mine) == len(theirs) and (op, target) != theirs[k]:
                    hits.append((i, j, 'operand %d target %d, the fan has %d %d' % ((op, target) + theirs[k])))

        # check 4: pair the fan's answers with the Japanese ones, in entry order
        fa = answers(fan)
        if not fa:
            continue
        if i not in jp:
            hits.append((i, 0, 'the Japanese script has no such entry'))
            continue
        ja = answers(A.parse_entry(jp[i])[0])
        sm = difflib.SequenceMatcher(None, [x[1] for x in ja], [x[1] for x in fa], False)
        for tag, x, y, z, w in sm.get_opcodes():
            if tag == 'equal' or (tag == 'replace' and y - x == w - z):
                for jrow, frow in zip(ja[x:y], fa[z:w]):
                    paired += 1
                    sf, sj = strip_of(frow[1]), strip_of(jrow[1])
                    if sf == sj or (sf, sj) in ACCEPTED_STRIPS:
                        continue
                    if want.get(sf) is None or want.get(sf) != want.get(sj):
                        hits.append((i, frow[0], 'strip %d is lettered with text %s, the Japanese row means '
                                     'strip %d, text %s' % (sf, want.get(sf), sj, want.get(sj))))
            elif i not in ACCEPTED_UNALIGNED:
                hits.append((i, (fa[z] if z < len(fa) else fa[-1])[0],
                             'the answers do not line up with the Japanese script (%s)' % tag))

    if not want:
        A.cannot('no strips in %s' % strips)
    A.compared('fan {E187} answers', fan_total, FAN_E187)
    print('{E187} occurrences checked: %d, paired with the Japanese script: %d' % (checked, paired))
    print('problems: %d' % len(hits))
    for i, j, why in hits:
        print('BAD entry %d str %d: %s' % (i, j, why))
    return 1 if hits else 0


A.guard(main)
