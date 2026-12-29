# -*- coding: utf-8 -*-
"""Test that the listed-row passes of the build stop when a listed row is not there, and that
audit_cmdloss.py and audit_indexargs.py report a stale or uncovered listed row. No ROM needed:
    python tools/test_build_guards.py
Every check is run on a clean copy (passes) and a damaged one (stops)."""
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audits'))
import build_spt
import eng_rows
import inject
import loc_patch
import sentence_breaks
import skipguard
import audit_cmdloss

BAD = []


def check(name, ok):
    print('  %-62s %s' % (name, 'ok' if ok else '*** FAIL ***'))
    if not ok:
        BAD.append(name)


def stops(fn, *names):
    try:
        fn()
    except SystemExit as ex:
        return all(n in str(ex) for n in names)
    return False


def entry(units):
    return build_spt.build_ds([0xE102], [(0, list(units))])


def guarded_rows():
    """skipguard and sentence_breaks, each on a one-row table and a made-up entry."""
    src = [0xFF21, 0x0A, 0xFF22, 0xE102]
    new = src[:2] + [0xE112, 5] + src[2:]
    keep = skipguard.SKIPGUARD
    skipguard.SKIPGUARD = {(3, 1): {'hash': skipguard._key(src), 'char': 5, 'insert_at': 2,
                                    'want': skipguard._key(new)}}
    try:
        e = {3: entry(src)}
        check('skipguard: the listed row is applied', skipguard.apply_all(e) == 1 and e[3] != entry(src))
        e = {3: entry(src[:2] + [0xFF23, 0xE102])}
        check('skipguard: a changed row stops the build and is named',
              stops(lambda: skipguard.apply_all(e), 'DS[3] str 1'))
        check('skipguard: a missing entry stops the build', stops(lambda: skipguard.apply_all({}), 'DS[3] str 1'))
    finally:
        skipguard.SKIPGUARD = keep
    check('sentence_breaks: an empty script stops the build and names rows',
          stops(lambda: sentence_breaks.apply_all({}), 'sentence_breaks', 'str '))
    for mod, table in ((sentence_breaks, 'SENTENCE_BREAKS'), (skipguard, 'SKIPGUARD')):
        e = {ei: entry(src) for ei, _ in getattr(mod, table)}
        check('%s: rows without the listed hash stop the build' % mod.__name__,
              stops(lambda: mod.apply_all(e), mod.__name__))


def waits_and_pads():
    old, new = inject.WAIT_FIXES[276]
    u = [0xFF21] + list(old) + [0xE102]
    conv = [list(u)]
    check('_fix_waits: one match is changed',
          inject._fix_waits(conv, 276) == 1 and conv[0] == [0xFF21] + list(new) + [0xE102])
    check('_fix_waits: no match stops the build', stops(lambda: inject._fix_waits([[0xFF21]], 276), 'entry 276'))
    check('_fix_waits: two matches stop the build',
          stops(lambda: inject._fix_waits([list(u), list(u)], 276), 'entry 276'))
    before, after, pad = inject.SAVE_PADS[4]
    conv = [list(before + after)]
    check('_pad_for_saves: one match is padded',
          inject._pad_for_saves(conv, 4) == 1 and conv[0] == list(before + pad + after))
    check('_pad_for_saves: no match stops the build',
          stops(lambda: inject._pad_for_saves([[0xFF21]], 4), 'entry 4'))


def listed_rows():
    """The list checks of audit_cmdloss.py: a reason has to cover the codes."""
    fan = [(0xE112, (1,))]
    ours = fan + [(0xE188, (5, 0))]
    check('cmdloss: a P row that only adds a sound passes', not audit_cmdloss.uncovered((0, 0), 'P', ours, fan))
    check('cmdloss: a P row that also adds {E257} is reported',
          bool(audit_cmdloss.uncovered((0, 0), 'P', ours + [(0xE257, (39, 0))], fan)))
    check('cmdloss: an R row with an added code is reported', bool(audit_cmdloss.uncovered((0, 0), 'R', ours, fan)))
    check('cmdloss: a letter that covers nothing is reported',
          bool(audit_cmdloss.uncovered((0, 0), 'PC', ours, fan)))


def english(rows):
    """A made-up script file in the Collection's layout (string 0 in the header)."""
    raw = [b''.join(struct.pack('<H', v ^ 0x55AA) for v in u + [0]) for u in rows]
    start = 18 + (len(rows) - 1) * 10 + 4
    head = struct.pack('<4sHHHHIH', b' TPS', 1, len(rows), 0, 0, start, len(rows[0]))
    offset, table = start + len(raw[0]), b''
    for u, r in zip(rows[1:], raw[1:]):
        table += struct.pack('<IIH', 0, offset, len(u))
        offset += len(r)
    return head + table + struct.pack('<I', 0) + b''.join(raw)


def english_files():
    """inject.read_english on a whole file and on damaged copies of it."""
    rows = [[0xE102], [0xFF21] * 40 + [0xE102], [0xFF22] * 40 + [0xE102]]
    whole = english(rows)
    half = len(whole) // 2
    keep = eng_rows.ROWS
    eng_rows.ROWS = {7: ('eng/x.bin', '6')}
    try:
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, 'dump'))
            os.mkdir(os.path.join(d, 'dump', 'eng'))
            path = os.path.join(d, 'dump', 'eng', 'x.bin')

            def write(data):
                with open(path, 'wb') as f:
                    f.write(data)

            write(whole)
            check('read_english: a whole file is read', len(inject.read_english(7, path)) == 3)
            for name, data in (('empty', b''), ('16 bytes', whole[:16]), ('cut in half', whole[:half]),
                               ('second half zeroed', whole[:half] + bytes(len(whole) - half)),
                               ('first half zeroed', bytes(half) + whole[half:]),
                               ('a filled string emptied', english([rows[0], rows[1], []]))):
                write(data)
                check('read_english: %s stops the build and is named' % name,
                      stops(lambda: inject.read_english(7, path), 'entry 7', 'eng/x.bin'))
            # these leave every terminator where it was, so only the characters tell
            last = len(whole) - 2 * len(rows[2]) - 2
            for name, data, why in (
                    ('one zeroed string', whole[:last] + bytes(2 * len(rows[2])) + whole[-2:], 'blank'),
                    ('a hole in the middle', whole[:last + 10] + bytes(20) + whole[last + 30:], 'blank'),
                    ('a Japanese file', english([rows[0], [0x3042, 0x30A2, 0x4E8B, 0xE102], rows[2]]),
                     'looks like the Japanese text')):
                write(data)
                check('read_english: %s stops the build and is named' % name,
                      stops(lambda: inject.read_english(7, path), 'entry 7', 'eng/x.bin', why))
            eng_rows.ROWS = {460: ('eng/Backup.bin', '6')}
            path = os.path.join(d, 'dump', 'eng', 'Backup.bin')
            write(english([rows[0], [0x3042], []]))
            out = inject.read_english(460, path)
            check('read_english: a changed Backup.bin does not stop, its strings are blank',
                  len(out) == 3 and not any(s[3] for s in out))
            path = os.path.join(d, 'dump', 'eng', 'x.bin')
            eng_rows.ROWS = {7: ('eng_trial/x.bin', '6')}
            write(whole)
            check('read_english: a stand-in for the listed file stops the build',
                  stops(lambda: inject.read_english(7, path), 'eng_trial/x.bin'))
    finally:
        eng_rows.ROWS = keep


def profile_ages():
    wide = lambda t: [0xFF3F if c == ' ' else ord(c) + 0xFEE0 for c in t]
    line = wide('Age: dead         Gender: Male')
    out = loc_patch._age_field(line, 'Age: dead', 'Deceased')
    check('profile age: the field is replaced, the rest of the header kept',
          out[:8] == wide('Deceased') and out[-12:] == line[-12:])
    check('profile age: another header stops the build',
          stops(lambda: loc_patch._age_field(wide('Age: 17 Gender: Male'), 'Age: dead', 'Deceased'), 'AGE_FIELDS'))


if __name__ == '__main__':
    english_files()
    profile_ages()
    guarded_rows()
    waits_and_pads()
    listed_rows()
    print('all passed' if not BAD else 'FAILED: %s' % BAD)
    sys.exit(1 if BAD else 0)
