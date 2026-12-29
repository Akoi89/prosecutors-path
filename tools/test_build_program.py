# -*- coding: utf-8 -*-
"""Test the build program's own behaviour: the input check and its hash list, the output name and its temporary file, the
order of the checks, the messages, the self-test and the voice decode rounding. No ROM, dump/ or Collection needed:
    python tools/test_build_program.py
GK2_TOOLS=<folder> runs it against another copy of tools/ (an older one should fail)."""
import ast
import contextlib
import errno
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.environ.get('GK2_TOOLS', HERE)
if TOOLS != HERE:
    sys.path.remove(HERE) if HERE in sys.path else None
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
sys.path.insert(0, TOOLS)
import build
import inject
import title_assets
import voices

BAD = []


def check(name, fn):
    """fn() true = ok; false or any exception = FAIL, so an older build.py fails instead of ending the run."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            ok = bool(fn())
    except BaseException as e:
        ok = False
        out.write('%s: %s' % (type(e).__name__, str(e)[:120]))
    print('  %-70s %s' % (name, 'ok' if ok else '*** FAIL ***'))
    if not ok:
        BAD.append(name)


def put(path, data=b'x'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    return path


@contextlib.contextmanager
def patched(*pairs):
    """patched((object, 'name', value), ...), put back afterwards."""
    keep = []
    try:
        for obj, name, value in pairs:
            keep.append((obj, name, getattr(obj, name)))
            setattr(obj, name, value)
        yield
    finally:
        for obj, name, value in reversed(keep):
            setattr(obj, name, value)


@contextlib.contextmanager
def fake_build(tmp, inject_main, apply, verified=True, extra=()):
    """build.main() with every step that needs game data replaced."""
    nothing = lambda *a, **k: None
    pairs = [(build, 'work', lambda *p: os.path.join(tmp, *p)), (build, 'find_bundle_dir', lambda root: tmp),
             (build, 'extract_rom', nothing), (build, 'extract_scripts', nothing), (build, 'extract_loc', nothing),
             (build, 'extract_loc_keys', nothing), (title_assets, 'extract', nothing), (voices, 'extract', nothing),
             (inject, 'main', inject_main), (title_assets, 'apply', apply),
             (build.locate, 'check_fan_rom', lambda p: (verified, '' if verified else 'this is not the AAI2 Final v2 ROM'))]
    try:
        import collection_check
        pairs.append((collection_check, 'check', lambda *a, **k: []))
    except ImportError:
        pass
    with patched(*(pairs + list(extra))):
        yield


def boom(*a, **k):
    raise RuntimeError('stopped on purpose')


def argv(tmp, out):
    return ['--no-pause', '--fan-rom', put(os.path.join(tmp, 'fan.nds')), '--collection', tmp, '-o', out]


def raises(fn, kind=BaseException):
    try:
        fn()
    except kind as e:
        return str(e) or type(e).__name__
    return None


# --- item 5: a failed build leaves no ROM -----------------------------------------------------------------------------

def failed_build(tmp):
    out = os.path.join(tmp, 'new.nds')
    good = put(os.path.join(tmp, 'old.nds'), b'good')
    with fake_build(tmp, lambda rom, part: put(part, b'half'), boom):
        for o in (out, good):
            if not raises(lambda: build.main(argv(tmp, o)), RuntimeError):
                return False
    left = [f for f in os.listdir(tmp) if f.endswith('.nds') and f not in ('fan.nds', 'old.nds')]
    return not left and open(good, 'rb').read() == b'good'


# --- item 6: a dropped ROM is checked before the Collection is looked for ---------------------------------------------

def wrong_rom_first(tmp):
    searched = []
    rom = put(os.path.join(tmp, 'wrong.nds'))
    with fake_build(tmp, boom, boom, verified=False,
                    extra=[(build.locate, 'find_collection', lambda *a: searched.append(1))]):
        msg = raises(lambda: build.main([rom]), SystemExit)
    return bool(msg) and not searched and 'fan patch' in msg


def both_warnings_name_pictures(tmp):
    rom = put(os.path.join(tmp, 'wrong.nds'))
    said = io.StringIO()
    ns = type('A', (), dict(fan_rom=rom, collection=None, skip_extract=True, out=None, any_rom=False))()
    with fake_build(tmp, boom, boom, verified=False, extra=[(build, 'yes', lambda *a, **k: False)]):
        with contextlib.redirect_stdout(said):
            build.wizard(ns)
        asked = said.getvalue()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            raises(lambda: build.main(argv(tmp, os.path.join(tmp, 'o.nds')) + ['--any-rom']))
    return all("fan patch's" in t and 'ictures' in t for t in (asked, said.getvalue()))


# --- finding 4, 6 and the published-hash line ---------------------------------------------------------------------------

def rename_messages(tmp):
    real = os.replace
    texts = []
    for failing in ('.nds', '.json'):
        part, man = put(os.path.join(tmp, 'p.building.nds')), put(os.path.join(tmp, 'p.building.json'))

        def replace(a, b):
            if a.endswith(failing):
                raise PermissionError(errno.EACCES, 'Access is denied', b)
            real(a, b)
        with patched((os, 'replace', replace)):
            texts.append(raises(lambda: build.publish(part, os.path.join(tmp, 'o.nds'), man, os.path.join(tmp, 'o.json')),
                                SystemExit))
    return 'The new ROM is at' in texts[0] and 'ROM is in place' in texts[1]


def full_disk_and_no_permission(tmp):
    for err, word in ((OSError(errno.ENOSPC, 'No space left on device', 'x.nds'), 'disk is full'),
                      (PermissionError(errno.EACCES, 'Permission denied', 'x.nds'), 'no permission')):
        said = io.StringIO()

        def main(e=err):
            raise e
        with patched((build, 'main', main)), contextlib.redirect_stderr(said), contextlib.redirect_stdout(said):
            if build.run() != 1:
                return False
        if word not in said.getvalue() or 'Traceback' in said.getvalue():
            return False
    return True


def failed_check_is_a_plain_error(tmp):
    """A BufCheckError ends the build with its reason, no traceback, exit 1, and the earlier ROM kept."""
    import bufcheck

    def refuse(*a, **k):
        raise bufcheck.BufCheckError('the banner CRC does not match its contents')

    good = put(os.path.join(tmp, 'old.nds'), b'good')
    said = io.StringIO()
    real = build.main
    with fake_build(tmp, lambda rom, part: put(part, b'half'), refuse,
                    extra=[(build, 'main', lambda: real(argv(tmp, good)))]):
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(said):
            code = build.run()
    text = said.getvalue()
    with open(good, 'rb') as f:
        kept = f.read() == b'good'
    return (code == 1 and kept and 'the banner CRC does not match its contents' in text and 'Traceback' not in text
            and not [f for f in os.listdir(tmp) if f.endswith('.building.nds')])


def name_keeps_its_dot(tmp):
    import rowfold

    def write(rom, part):
        put(part, b'rom')
        put(rowfold.manifest_path(part), b'{}')
    with fake_build(tmp, write, lambda *a, **k: None, extra=[(build, 'build_rom', lambda a, d, part, t: write(None, part))]):
        build.main(argv(tmp, os.path.join(tmp, 'GK2-v1.11')))
    return all(os.path.exists(os.path.join(tmp, n)) for n in ('GK2-v1.11.nds', 'GK2-v1.11.split_manifest.json'))


def says_published_or_not(tmp):
    said = io.StringIO()
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', lambda a, d, part, t: put(part, b'rom'))]):
        for sha, word in ((hashlib.sha256(b'rom').hexdigest(), 'This is the published'), ('0' * 64, 'does NOT have')):
            said = io.StringIO()
            with patched((build, 'REFERENCE_ROM_SHA256', sha), (build, 'REFERENCE_ROM_PUBLIC_SHA256', sha)):
                with contextlib.redirect_stdout(said):
                    build.main(argv(tmp, os.path.join(tmp, 'o.nds')))
                published = build.published_line(os.path.join(tmp, 'o.nds'))[0]
            if word not in said.getvalue() or published != (sha != '0' * 64):
                return False
            if (sha == '0' * 64) != ('please report' in said.getvalue()):
                return False
    return True


# --- the input check as main() uses it, and what main() does when something goes wrong ------------------------------------

def changed_input_reaches_the_end(tmp):
    import collection_check as cc
    import collection_hashes as ch
    d = os.path.join(tmp, 'dump')
    put(os.path.join(d, 'eng', 'a.bin'), b'words')
    table = {'eng/a.bin': cc.digest(os.path.join(d, 'eng', 'a.bin'))}
    real = cc.check                                  # fake_build stubs it
    put(os.path.join(d, 'eng', 'a.bin'), b'other words')
    put(os.path.join(d, 'eng', 'zz.bin'))

    def step(a, dumpdir, part, total):
        open(os.path.join(dumpdir, 'eng', 'zz.bin'), 'rb').close()      # a file no list knows
        put(part, b'rom')
    said = io.StringIO()
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', step), (ch, 'COLLECTION', table), (ch, 'FAN', {}),
                                            (ch, 'SIZES', {})]):
        with patched((cc, 'check', real)), contextlib.redirect_stdout(said):
            build.main(argv(tmp, os.path.join(tmp, 'o.nds')))
    t = said.getvalue()
    end = t[t.index('finished:'):]
    return ('1 input file(s) differ' in t and 'eng/a.bin' in end and 'will not match' in end
            and 'Verify integrity' in end and 'not in its list of checked inputs: eng/zz.bin' in end
            and 'afresh' in cc.warning(['x'], False, 'url', reused=True))


def first_error_survives_cleanup(tmp):
    def step(a, dumpdir, part, total):
        put(part, b'half')
        raise RuntimeError('REAL CAUSE')

    def held(p):
        raise PermissionError(errno.EACCES, 'Access is denied', p)
    said = io.StringIO()
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', step), (os, 'remove', held)]):
        with contextlib.redirect_stdout(said):
            msg = raises(lambda: build.main(argv(tmp, os.path.join(tmp, 'o.nds'))), Exception)
    return msg == 'REAL CAUSE' and 'could not be removed' in said.getvalue()


def unreadable_finished_rom(tmp):
    def held(p):
        raise PermissionError(errno.EACCES, 'Permission denied', p)
    said = io.StringIO()
    out = os.path.join(tmp, 'o.nds')
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', lambda a, d, part, t: put(part, b'rom')),
                                            (build, 'published_line', held)]):
        with contextlib.redirect_stdout(said):
            code = build.main(argv(tmp, out))
    t = said.getvalue()
    return code == 0 and os.path.exists(out) and 'could not be read back' in t and 'No new ROM' not in t


def folder_output_is_refused_first(tmp):
    built = []
    for given, folder in (('o', 'o.nds'), ('d', 'd')):
        os.makedirs(os.path.join(tmp, folder))
        with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', lambda *a: built.append(1))]):
            msg = raises(lambda: build.main(argv(tmp, os.path.join(tmp, given))), SystemExit)
        if not msg or 'folder' not in msg:
            return False
    return not built


# --- what ships beside the code ------------------------------------------------------------------------------------------

def hashes_belong_to_the_version(tmp):
    return build.REFERENCE_VERSION == build.VERSION


def hash_list_is_the_one_written(tmp):
    import collection_check as cc
    import collection_hashes as ch
    return (cc.table_digest(ch.COLLECTION, ch.FAN, ch.SIZES) == ch.TABLE_SHA256
            and cc.write(tmp, os.path.join(tmp, 'h.py')) == (0, 0)
            and 'TABLE_SHA256' in open(os.path.join(tmp, 'h.py')).read())


# the rounding table as it was measured (FMOD 2.00.34): change it only together with a new measurement
ROUNDING_SHA256 = 'b3f135fcd9937a20cca4ac0023f69609996fd8f2d9b99a3568757bc41f631c99'


def rounding_table_is_whole(tmp):
    import base64
    import zlib
    t = voices.DECODE_ROUNDING
    samples = 0
    for packed in t.values():
        data, n = zlib.decompress(base64.b64decode(packed)), 0
        samples += sum(1 for b in data if b < 128)          # one varint ends at each byte below 128
    return (len(t) == 20 and samples == 850
            and hashlib.sha256(repr(sorted(t.items())).encode()).hexdigest() == ROUNDING_SHA256)


# --- no path into dump/ built from a tool's own folder (it is the unpack folder when frozen) -------------------------------

def paths_from_own_folder(source):
    """Line numbers where a path into dump/ or out/ is put together from __file__ or a name made from it."""
    tree = ast.parse(source)
    names = {'__file__'}

    def uses(node):
        return any(isinstance(n, ast.Name) and n.id in names for n in ast.walk(node))
    for _ in range(3):
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and uses(n.value):
                names.update(t.id for t in n.targets if isinstance(t, ast.Name))
    bad = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.Call, ast.BinOp)) and uses(n):
            if any(isinstance(c, ast.Constant) and isinstance(c.value, str)
                   and re.match(r'(\.\./)*(dump|out)(/|$)', c.value) for c in ast.walk(n)):
                bad.append(n.lineno)
    return bad


def no_tool_looks_beside_itself(tmp):
    found = []
    for f in sorted(os.listdir(TOOLS)):
        if f.endswith('.py') and f != 'paths.py' and not f.startswith(('test_', 'newspaper_patch_')):
            with open(os.path.join(TOOLS, f), encoding='utf-8-sig') as fh:
                found += ['%s:%d' % (f, l) for l in paths_from_own_folder(fh.read())]
    if found:
        sys.__stderr__.write('  path from the tool folder: %s\n' % ', '.join(sorted(set(found))))
    bad = "R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nS = os.path.join(R, 'dump', 'x.bin')\n"
    return not found and paths_from_own_folder(bad) == [2]


def selftest_refuses_a_path_beside_the_tools(tmp):
    shutil.copytree(TOOLS, os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(os.path.dirname(HERE), 'dump'), os.path.join(tmp, 'dump'),
                    ignore=lambda d, names: [n for n in names if n not in
                                             ('ctrl_args.json', 'ds_to_collection_final.json', 'jp_structure.json')])
    with open(os.path.join(tmp, 'tools', 'txtcut.py'), 'a', encoding='utf-8') as f:
        f.write("\n_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
                "SRC = os.path.join(_REPO, 'dump', 'ds_fan', 'jpn', 'upcut_local.bin')\n")
    r = subprocess.run([sys.executable, os.path.join(tmp, 'tools', 'build.py'), '--selftest'], capture_output=True)
    return r.returncode == 1 and b'looked for beside the tools: txtcut.SRC' in r.stdout


# --- item 4: the input check ---------------------------------------------------------------------------------------------

def png(path, colour):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new('RGB', (40, 40), colour).save(path)
    return path


def input_check(tmp):
    import collection_check as cc
    import collection_hashes as ch
    d = os.path.join(tmp, 'dump')
    files = {'eng/a.bin': b'words', 'loc_en.json': b'{"a":\n1}', 'title/p.png': None}
    for rel, data in files.items():
        p = os.path.join(d, rel)
        png(p, (1, 2, 3)) if data is None else put(p, data)
    table = {rel: cc.digest(os.path.join(d, rel)) for rel in files}
    with patched((ch, 'COLLECTION', table), (ch, 'FAN', {}), (ch, 'SIZES', {})):
        if cc.check(d) != []:
            return False
        put(os.path.join(d, 'loc_en.json'), b'{"a":\r\n1}')                # the other line ending is the same content
        if cc.check(d) != []:
            return False
        put(os.path.join(d, 'eng/a.bin'), b'other words')
        if cc.check(d) != ['eng/a.bin']:
            return False
        whole = open(os.path.join(d, 'title/p.png'), 'rb').read()
        for rel, data in (('eng/a.bin', b''), ('title/p.png', whole[:len(whole) // 2]), ('loc_en.json', None)):
            p = os.path.join(d, rel)
            keep = open(p, 'rb').read()
            os.remove(p) if data is None else put(p, data)
            msg = raises(lambda: cc.check(d), SystemExit)
            put(p, keep)
            if not msg or rel not in msg:
                return False
    return 'WARNING' in cc.warning(['eng/a.bin'], False, 'url') and 'will not match' in cc.warning(['x'], False, 'url')


def unlisted_reads_are_seen(tmp):
    import collection_check as cc
    d = os.path.join(tmp, 'dump')
    put(os.path.join(d, 'eng', 'new_file.bin'))
    r = cc.Recorder(d)
    r.start()
    try:
        open(os.path.join(d, 'eng', 'new_file.bin'), 'rb').close()
        put(os.path.join(d, 'title', 'made_by_the_build.bin'))
        open(os.path.join(d, 'title', 'made_by_the_build.bin'), 'rb').close()
    finally:
        r.stop()
    return r.unlisted() == ['eng/new_file.bin']


def list_covers_what_the_build_asks_for(tmp):
    """Every file a tool names as needed, every script the map points at and every 'dump/...' file in the build tools."""
    import collection_check as cc
    import collection_hashes as ch
    listed = set(ch.COLLECTION) | set(ch.FAN) | set(cc.NOT_INPUTS)
    want = {os.path.relpath(p, 'dump').replace(os.sep, '/')
            for p in title_assets.required('dump') + voices.required('dump')}
    want |= {'loc_en.json', 'loc_ja.json', 'loc_keys.json'}
    with open(os.path.join(os.path.dirname(HERE), 'dump', 'ds_to_collection_final.json')) as f:
        for v in json.load(f).values():
            name = v['name']        # inject.eng_path also tries the name without its _dl ending
            tried = [name] + [name[:-len(x)] for x in ('_tridl', '_dl') if name.endswith(x)]
            if not {d + n + '.bin' for d in ('eng/', 'eng_trial/') for n in tried} & listed:
                want.add('eng/' + name + '.bin')
    for f in sorted(os.listdir(TOOLS)):
        if not f.endswith('.py') or f.startswith(('test_', 'newspaper_patch_', 'collection_')):
            continue
        with open(os.path.join(TOOLS, f), encoding='utf-8-sig') as fh:
            source = fh.read()
        # the fan ROM's containers, named the way the DS names them
        want |= {'ds_fan/' + n for n in re.findall(r"""['"]((?:com|jpn)/\w+\.(?:bin|sdat))['"]""", source)}
        # os.path.join(dumpdir, 'title', 'x', 'y.png') and work('dump', ...) with the file spelled out
        for n in ast.walk(ast.parse(source)):
            if isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', None)) in ('join', 'work'):
                parts = []
                for x in reversed(n.args):
                    if not (isinstance(x, ast.Constant) and isinstance(x.value, str)):
                        break
                    parts.insert(0, x.value)
                if parts[:1] == ['dump']:
                    parts = parts[1:]
                if (len(parts) > 1 and parts[0] in ('ds_fan', 'eng', 'eng_trial', 'jpn', 'jpn_trial', 'title', 'voice')
                        and '.' in parts[-1]):
                    name = '/'.join(parts)
                    if 'ds_fan/' + name not in listed:          # joined onto the fan ROM's folder by the caller
                        want.add(name)
    for mod in ('inject', 'bufcheck', 'logic_cards', 'logic_names', 'choice_strips', 'title_text', 'plates'):
        with open(os.path.join(TOOLS, mod + '.py'), encoding='utf-8') as f:
            want |= set(re.findall(r"""['"]dump/([\w./()-]+\.\w+)['"]""", f.read())) - {'ds_jp/jpn/spt.bin'}
    want.discard('eng/logicKW.bin')       # the map names it, but the Collection has no English file of that name
    missing = sorted(want - listed)
    if missing:
        sys.__stderr__.write('  not in collection_hashes.py: %s\n' % ', '.join(missing[:10]))
    return len(want) > 100 and not missing


# --- finding 3, item 2, item 1 -----------------------------------------------------------------------------------------

def selftest_wants_content(tmp):
    shutil.copytree(TOOLS, os.path.join(tmp, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
    os.makedirs(os.path.join(tmp, 'dump'))
    for f in ('ctrl_args.json', 'ds_to_collection_final.json', 'jp_structure.json'):
        shutil.copy(os.path.join(os.path.dirname(HERE), 'dump', f), os.path.join(tmp, 'dump'))
    run = lambda: subprocess.run([sys.executable, os.path.join(tmp, 'tools', 'build.py'), '--selftest'],
                                 capture_output=True).returncode
    if run() != 0:
        return False
    for f, data in (('logic_fan_text.json', b'{}'), ('cg_art_final/008.png', b'')):
        p = os.path.join(tmp, 'tools', *f.split('/'))
        with open(p, 'rb') as fh:
            keep = fh.read()
        put(p, data)
        if run() == 0:
            return False
        put(p, keep)
    return True


def voice_decode_is_rounded_to_one_result(tmp):
    samples = [100, -200, 300, -400]
    buf = io.BytesIO()
    w = wave.open(buf, 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
    w.writeframes(struct.pack('<4h', *samples))
    w.close()
    raw = buf.getvalue()
    import base64
    import zlib
    packed = base64.b64encode(zlib.compress(bytes([1 * 2 + 1, 2 * 2]))).decode()     # sample 1 up, sample 3 down
    p = put(os.path.join(tmp, 'a.wav'), raw)
    with patched((voices, 'DECODE_ROUNDING', {hashlib.sha256(raw).hexdigest(): packed})):
        return (voices.read_wav_mono(p)[0] == [100.0, -199.0, 300.0, -401.0]
                and voices.canonical_wav(raw + b'\0\0') == raw + b'\0\0'
                and len(voices.DECODE_ROUNDING) == 1)


def fonts_name_their_layout(tmp):
    for mod in ('title_text', 'choice_strips'):
        with open(os.path.join(TOOLS, mod + '.py'), encoding='utf-8') as f:
            calls = [l for l in f if 'ImageFont.truetype(' in l]
        if not calls or any('ImageFont.Layout.BASIC' not in l for l in calls):
            return False
    return True


# --- what the reviewer's second round planted ---------------------------------------------------------------------------

def recorder_is_stopped(tmp):
    import collection_check as cc
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', lambda a, d, part, t: put(part, b'rom'))]):
        build.main(argv(tmp, os.path.join(tmp, 'o.nds')))
        if cc.Recorder._active is not None:
            return False
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', boom)]):
        raises(lambda: build.main(argv(tmp, os.path.join(tmp, 'p.nds'))), RuntimeError)
    return cc.Recorder._active is None


def fan_list_only_for_the_right_rom(tmp):
    """The fan ROM's own files are compared for a verified ROM and left alone with --any-rom."""
    import collection_check as cc
    import collection_hashes as ch
    real = cc.check                                  # fake_build stubs it
    put(os.path.join(tmp, 'dump', 'ds_fan', 'a.bin'), b'another rom')
    for verified, more in ((True, []), (False, ['--any-rom'])):
        said = io.StringIO()
        with fake_build(tmp, boom, boom, verified=verified,
                        extra=[(build, 'build_rom', lambda a, d, part, t: put(part, b'rom')), (ch, 'COLLECTION', {}),
                               (ch, 'FAN', {'ds_fan/a.bin': '0' * 64}), (ch, 'SIZES', {})]):
            with patched((cc, 'check', real)), contextlib.redirect_stdout(said):
                build.main(argv(tmp, os.path.join(tmp, 'o.nds')) + more)
        if ('ds_fan/a.bin' in said.getvalue()) != verified:
            return False
    return True


def output_never_the_fan_rom(tmp):
    built = []
    with fake_build(tmp, boom, boom, extra=[(build, 'build_rom', lambda a, d, part, t: built.append(put(part, b'rom')))]):
        args = argv(tmp, os.path.join(tmp, 'fan.nds'))
        msg = raises(lambda: build.main(args), SystemExit)
    with open(os.path.join(tmp, 'fan.nds'), 'rb') as f:
        return bool(msg) and 'overwrite' in msg and not built and f.read() == b'x'


# A second written copy of the version and its two ROM hashes. It can only show that the two copies agree: a digit changed in
# build.py, or VERSION raised with the old hashes kept, fails here. It cannot show that either copy is right. Only a real
# build and --verify (with and without the newspaper patches) does that; update both places from that build.
PUBLISHED = ('1.11.7', '178afaa5d6925808436067dd44753c6ad7035b1be58425ed3a00f017bed56c96',
             '04d73a0a9fcfe305cb344ca036852ba78185a3bf5644be9f83b2518389f06c77')


def hashes_agree_with_the_second_copy(tmp):
    return (build.VERSION, build.REFERENCE_ROM_SHA256, build.REFERENCE_ROM_PUBLIC_SHA256) == PUBLISHED


def workflow_pins_the_voice_decoder(tmp):
    """voices.DECODE_ROUNDING was measured with the FMOD that this fmod_toolkit ships."""
    with open(os.path.join(os.path.dirname(HERE), '.github', 'workflows', 'build.yml'), encoding='utf-8') as f:
        return any('pip install' in l and ' fmod_toolkit==0.1.3' in l for l in f)


CHECKS = [
    ('item 1: every font load asks for the basic layout', fonts_name_their_layout),
    ('item 2: a known other decode of a voice clip is rounded to the reference one', voice_decode_is_rounded_to_one_result),
    ('item 4: clean passes, changed warns, missing/empty/cut stop by name', input_check),
    ('item 4: a file read but not listed is reported', unlisted_reads_are_seen),
    ('item 4: the list has every file the build asks for', list_covers_what_the_build_asks_for),
    ('item 4: the end says whether the ROM has the published hash', says_published_or_not),
    ('item 5: a failed build leaves no ROM and keeps the old one', failed_build),
    ('a failed build check is a plain error line, the old ROM kept', failed_check_is_a_plain_error),
    ('item 6: a wrong dropped ROM stops before the Collection search', wrong_rom_first),
    ('finding 3: the self-test refuses an empty JSON or picture', selftest_wants_content),
    ('finding 4: each rename has its own message', rename_messages),
    ('finding 5: both wrong-ROM warnings say pictures can stay the fan\'s', both_warnings_name_pictures),
    ('finding 6: full disk and no permission give a plain message', full_disk_and_no_permission),
    ('finding 6: -o GK2-v1.11 keeps the .11 in both file names', name_keeps_its_dot),
    ('a changed input is warned about at the end, an unlisted read too', changed_input_reaches_the_end),
    ('the first error is reported when the unfinished ROM cannot be removed', first_error_survives_cleanup),
    ('a finished ROM that cannot be read back is not called missing', unreadable_finished_rom),
    ('an output that is a folder is refused before the build', folder_output_is_refused_first),
    ('the published hashes were made for this VERSION', hashes_belong_to_the_version),
    ('the input hash list is the one that was written', hash_list_is_the_one_written),
    ('the voice rounding table is the measured one', rounding_table_is_whole),
    ('no tool builds a dump/ path from its own folder', no_tool_looks_beside_itself),
    ('the self-test refuses a dump/ path beside the tools', selftest_refuses_a_path_beside_the_tools),
    ('the read recorder is stopped, after a good build and a failed one', recorder_is_stopped),
    ('the fan ROM files are checked for a verified ROM, not with --any-rom', fan_list_only_for_the_right_rom),
    ('the fan ROM is never the output', output_never_the_fan_rom),
    ('version and ROM hashes agree with the second written copy', hashes_agree_with_the_second_copy),
    ('the workflow pins the voice decoder', workflow_pins_the_voice_decoder),
]

if __name__ == '__main__':
    for name, fn in CHECKS:
        with tempfile.TemporaryDirectory() as tmp:
            check(name, lambda: fn(tmp))
    print('all passed' if not BAD else 'FAILED: %d of %d' % (len(BAD), len(CHECKS)))
    sys.exit(1 if BAD else 0)
