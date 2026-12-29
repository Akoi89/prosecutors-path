# -*- coding: utf-8 -*-
"""What every audit has to get right before its own question means anything.

The 2026-12-24 audit of the audits planted faults and watched several of them pass after comparing
nothing: an entry that was missing or would not parse was skipped, a ROM given where spt.bin was
wanted gave "compared: 0" and success, a traceback counted as a red result. The rules now live here,
once, so the audits cannot drift apart again:

  exit 0  everything was compared and nothing is wrong
  exit 1  something is wrong, and every line saying so starts "BAD entry N"
  exit 2  the audit could not do its job: bad argument, unreadable file, or too little compared

The fan side of an audit is the fan script, given as the fan's spt.bin or a fan .nds. It is checked
against its hash, so that a built ROM passed in its place cannot make everything "equal the fan".
"""
import hashlib
import json
import os
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'tools'))

# jpn/spt.bin of AAI2 Final v2, and what it holds. The floors are these real figures.
FAN_SPT_SHA256 = '7149b8b150c9f4dc9c78446be59bba5f397e78e00ca4b021c00a6ad496b001f5'
FAN_ENTRIES = 443
FAN_STRINGS = 10705


class Cannot(Exception):
    pass


def cannot(msg):
    print('CANNOT RUN: %s' % msg)
    sys.exit(2)


def guard(main):
    """Run an audit. Any exception is "could not do it" (exit 2), never a result."""
    try:
        rc = main()
    except SystemExit:
        raise
    except Exception as ex:                                   # noqa: BLE001
        cannot('%s: %s' % (type(ex).__name__, ex))
    sys.exit(rc or 0)


def read(path):
    if not os.path.isfile(path):
        cannot('no such file: %s' % path)
    with open(path, 'rb') as f:
        return f.read()


def default_built():
    out = os.path.join(REPO, 'out')
    p = os.path.join(out, 'GK2 (Official English, DS port).nds')
    if os.path.exists(p):
        return p
    cand = [f for f in os.listdir(out) if f.lower().endswith('.nds')] if os.path.isdir(out) else []
    if len(cand) == 1:
        return os.path.join(out, cand[0])
    cannot('no built ROM in %s - run a build first, or pass one as the first argument' % out)


def locate_fan_rom():
    import locate
    rom, _ = locate.find_fan_rom([REPO, os.path.dirname(REPO), os.getcwd()])
    if not rom:
        cannot('could not find your AAI2 Final v2 ROM - pass it as the second argument')
    return rom


def file_of(rom, name, path):
    """One file out of a ROM image; exit 2 when the image does not hold it."""
    from inject import file_id
    try:
        fat = struct.unpack_from('<I', rom, 0x48)[0]
        fid = file_id(rom, name)
        a, b = struct.unpack_from('<II', rom, fat + fid * 8)
    except Exception:                                         # noqa: BLE001
        cannot('%s is not a ROM holding %s' % (path, name))
    if not 0 < a < b <= len(rom):
        cannot('%s: %s lies outside the file' % (path, name))
    return rom[a:b]


def container(blob, path='the script'):
    """{index: bytes} of an (offset, size) archive such as spt.bin."""
    if len(blob) < 8:
        cannot('%s is too short to be a script archive' % path)
    n = struct.unpack_from('<I', blob, 0)[0] // 8
    if not 0 < n <= len(blob) // 8:
        cannot('%s is not a script archive' % path)
    out = {}
    for i in range(n):
        o, s = struct.unpack_from('<II', blob, i * 8)
        if o + s > len(blob):
            # a cut archive: what is left of the entry is judged by the entry checks
            s = max(0, len(blob) - o)
        out[i] = blob[o:o + s]
    return out


def parse_entry(e):
    """([units of each string], [strings cut short of their declared length])."""
    import spt
    strs, short = [], []
    for j, _a, length, u in spt.all_strings(e, True):
        strs.append(list(u))
        if len(u) != length:
            short.append(j)
    return strs, short


def fan_blob(arg=None):
    """The fan's spt.bin from its own file or from a fan .nds, verified."""
    if arg is None:
        arg = os.path.join(REPO, 'dump', 'ds_fan', 'jpn', 'spt.bin')
        if not os.path.exists(arg):
            arg = locate_fan_rom()
    data = read(arg)
    blob = file_of(data, 'jpn/spt.bin', arg) if arg.lower().endswith('.nds') else data
    if hashlib.sha256(blob).hexdigest() != FAN_SPT_SHA256:
        cannot('%s does not hold the fan script (AAI2 Final v2 jpn/spt.bin)' % arg)
    return blob


def fan_rom(arg=None):
    """A fan ROM, for audits that need its fonts or pictures. A spt.bin argument is checked and
    then the ROM is looked for where the build looks."""
    if arg is None:
        return locate_fan_rom()
    fan_blob(arg)
    return arg if arg.lower().endswith('.nds') else locate_fan_rom()


def not_fan(blob, path):
    """The built side must be a built script: the fan's own would pass everything as "equal the fan"."""
    if hashlib.sha256(blob).hexdigest() == FAN_SPT_SHA256:
        cannot('%s holds the fan script unchanged, so it is not a built ROM' % path)


class Script(object):
    """A built ROM's script beside the fan's. .ours / .fan are {entry: [string units]}."""


def load(rom_path=None, fan_arg=None, fold=True, fan=None):
    """Read both scripts and refuse to go on past a broken one. fold=False keeps the split
    rows where the build put them (the layout the engine reads)."""
    import rowfold
    s = Script()
    s.path = os.path.abspath(rom_path) if rom_path else default_built()
    s.rom = read(s.path)
    s.raw = file_of(s.rom, 'jpn/spt.bin', s.path)
    not_fan(s.raw, s.path)
    s.fan_blob = fan if fan is not None else fan_blob(fan_arg)
    ref = container(s.fan_blob, 'the fan script')
    ours = container(s.raw, s.path)
    mp = rowfold.manifest_path(s.path)
    try:
        man = {int(k): v for k, v in json.load(open(mp)).items()} if os.path.exists(mp) else {}
    except Exception as ex:                                   # noqa: BLE001
        cannot('unreadable split manifest %s: %s' % (mp, ex))

    bad, s.fan = [], {}
    for i, f in sorted(ref.items()):
        if f[:4] != b' TPS':
            if f and not ours.get(i):
                bad.append((i, 'missing or empty, the fan has data'))
            continue
        fstrs, fshort = parse_entry(f)
        s.fan[i] = fstrs
        e = ours.get(i)
        if not e:
            bad.append((i, 'missing or empty'))
            continue
        if e[:4] != b' TPS':
            bad.append((i, 'is not a script entry'))
            continue
        try:
            strs, short = parse_entry(e)
        except Exception as ex:                               # noqa: BLE001
            bad.append((i, 'does not parse (%s)' % type(ex).__name__))
            continue
        want = len(fstrs) + len(man.get(i, ()))
        if len(strs) != want:
            bad.append((i, 'has %d strings, expected %d%s'
                        % (len(strs), want, '' if os.path.exists(mp) else ' (no split manifest)')))
        elif set(short) - set(fshort):
            bad.append((i, 'string %d is cut short of its declared length' % min(set(short) - set(fshort))))
    if len(s.fan) < FAN_ENTRIES or sum(map(len, s.fan.values())) < FAN_STRINGS:
        cannot('the fan script holds %d entries, expected %d' % (len(s.fan), FAN_ENTRIES))
    if bad:
        for i, why in bad:
            print('BAD entry %d: %s' % (i, why))
        print('%d broken script entries; nothing else was compared' % len(bad))
        sys.exit(1)

    if fold:
        try:
            s.blob = rowfold.fold_spt(s.raw, s.path, s.fan_blob)
        except Exception as ex:                               # noqa: BLE001
            print('BAD %s' % ex)
            sys.exit(1)
    else:
        s.blob = s.raw
    s.entries = container(s.blob, s.path)
    s.ours = {i: parse_entry(s.entries[i])[0] for i in s.fan}
    return s


def compared(what, n, floor):
    """Print the denominator, and refuse to call it a pass when it is below the floor."""
    print('%s compared: %d (floor %d)' % (what, n, floor))
    if n == 0 or n < floor:
        cannot('only %d %s compared, at least %d expected' % (n, what, floor))


def commands(u):
    """[(position, code, argument tuple)], walked with the arities so that an argument is never
    taken for a code."""
    from dstext import ARGS
    out, k, n = [], 0, len(u)
    while k < n:
        v = u[k]
        if 0xE000 <= v <= 0xF8FF:
            a = ARGS.get(v, 0)
            out.append((k, v, tuple(u[k + 1:k + 1 + a])))
            k += 1 + a
        else:
            k += 1
    return out
