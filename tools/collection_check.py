# -*- coding: utf-8 -*-
"""Are the extracted files the ones this version was made from?

collection_hashes.py lists the sha256 of every file extracted from the Collection (and from the fan ROM). Before anything is
injected:
    a listed file that is missing, empty or cut off stops the build by name;
    a listed file with other content is only reported (another Collection update may be fine), and the build goes on.
While the build runs, the files it reads under dump/ are recorded, so that a file the list does not know is reported instead
of going unchecked.

    python tools/collection_check.py --write DUMPDIR     rewrite the list from a fresh extraction (Collection and fan ROM)
"""
import hashlib
import io
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collection_hashes

# read from dump/ but not extracted input: they ship with the tool, or are caches the build writes itself
NOT_INPUTS = ('ctrl_args.json', 'ds_to_collection_final.json', 'jp_structure.json',
              'ds_font_widths.json', 'ds_font_widths_small.json')


def digest(path):
    """sha256 of what the file says: a PNG by its pixels and JSON with either line ending, because both are written
    differently on different systems; a voice clip after the decoder rounding the build applies anyway."""
    low = path.lower()
    if low.endswith('.png'):
        from PIL import Image
        with Image.open(path) as im:
            return hashlib.sha256(repr((im.mode, im.size)).encode() + im.tobytes()).hexdigest()
    with open(path, 'rb') as f:
        data = f.read()
    if low.endswith('.json'):
        data = data.replace(b'\r\n', b'\n')
    elif low.endswith('.wav'):
        import voices
        data = voices.canonical_wav(data)
    return hashlib.sha256(data).hexdigest()


def table_end(data):
    """Where the last string of a script file ends by its own table, or None when the table cannot tell (the debug and
    one-line scripts)."""
    import spt
    head, recs = spt.parse(data, False)
    offs = [b for _a, b, _c in recs]
    if not offs or offs != sorted(offs) or head['lead'] == 0xFFFF:
        return None
    return max([head['dstart'] + 2 * head['lead']] + [b + 2 * c for _a, b, c in recs])


def cut_off(path, size=None):
    """True when a file is empty or ends before its own header says it does. `size` is the listed size of a script whose
    header cannot say. Only asked about a file that does not match."""
    with open(path, 'rb') as f:
        data = f.read()
    low = path.lower()
    try:
        if not data or (size is not None and len(data) < size):
            return True
        if low.endswith('.png'):
            from PIL import Image
            with Image.open(io.BytesIO(data)) as im:
                im.load()
        elif low.endswith('.wav'):
            return struct.unpack_from('<I', data, 4)[0] + 8 > len(data)
        elif low.endswith('.json'):
            json.loads(data.decode('utf-8'))
        elif low.endswith('.otf'):
            for i in range(struct.unpack_from('>H', data, 4)[0]):
                off, length = struct.unpack_from('>II', data, 12 + 16 * i + 8)
                if off + length > len(data):
                    return True
        elif data[:4] == b' TPS':
            end = table_end(data)
            return end is not None and end > len(data)
    except Exception:
        return True
    return False


def _names(names, limit=20):
    out = '\n'.join('    ' + n for n in names[:limit])
    if len(names) > limit:
        out += '\n    and %d more' % (len(names) - limit)
    return out


def check(dumpdir, fan_rom_verified=True):
    """-> the listed files whose content differs. Raises SystemExit naming every missing, empty or cut file."""
    wanted = dict(collection_hashes.COLLECTION)
    if fan_rom_verified:        # with --any-rom the fan ROM's own files are expected to differ
        wanted.update(collection_hashes.FAN)
    broken, changed = [], []
    for rel in sorted(wanted):
        path = os.path.join(dumpdir, *rel.split('/'))
        if not os.path.isfile(path):
            broken.append('%s (missing)' % rel)
            continue
        try:
            same = os.path.getsize(path) > 0 and digest(path) == wanted[rel]
        except Exception:
            same = False
        if not same:
            if cut_off(path, collection_hashes.SIZES.get(rel)):
                broken.append('%s (%s)' % (rel, 'cut off or unreadable' if os.path.getsize(path) else 'empty'))
            else:
                changed.append(rel)
    if broken:
        raise SystemExit('the build cannot start: %d file%s in %s %s missing, empty or cut off:\n%s\n'
                         'Run the program again with the Collection installed, so that it reads these files afresh (if you typed '
                         '--skip-extract, leave that out).\nIf it happens again, your copy of the Collection may be damaged or a '
                         'different version; please report it.'
                         % (len(broken), '' if len(broken) == 1 else 's', dumpdir,
                            'is' if len(broken) == 1 else 'are', _names(broken)))
    return changed


def warning(changed, rom_is_published, issues, reused=False):
    """rom_is_published: True, False, or None when the ROM could not be read back. reused: the files come from an earlier
    run of the program instead of having just been read from the Collection."""
    state = {True: 'The ROM still has the published hash.',
             False: 'The ROM will not match the published hash, and text, sound or pictures in it may differ.',
             None: 'Whether the ROM has the published hash is not known.'}[rom_is_published]
    first = ('First try this: these files are left over from an earlier run. Run the program again with the Collection\n'
             'installed, so that it reads them afresh (if you typed --skip-extract, leave that out).' if reused else
             'These files were read from your Collection just now. First try this: in Steam, right-click the game, choose\n'
             'Properties, Installed Files, Verify integrity of game files, then run this program again.')
    return ('\nWARNING: %d input file%s not the one%s this version was made from:\n%s\n%s\n%s\n'
            'If they still differ, a different update of the Collection may be fine. Please report it at\n'
            '%s with the list above.'
            % (len(changed), ' is' if len(changed) == 1 else 's are', '' if len(changed) == 1 else 's', _names(changed),
               state, first, issues))


def table_digest(collection, fan, sizes):
    """One hash over the whole list, written into it: a list edited by hand or damaged is then noticed."""
    return hashlib.sha256(repr([sorted(t.items()) for t in (collection, fan, sizes)]).encode()).hexdigest()


# --- what the build reads ---------------------------------------------------------------------------------------------

class Recorder:
    """Records the files opened under dumpdir from start() to stop()."""
    _active = None
    _hooked = False

    def __init__(self, dumpdir):
        self.root = os.path.normcase(os.path.abspath(dumpdir)) + os.sep
        self.read, self.written = set(), set()

    def start(self):
        if not Recorder._hooked:
            sys.addaudithook(Recorder._hook)        # cannot be removed again, so there is one hook and a switch
            Recorder._hooked = True
        Recorder._active = self

    def stop(self):
        Recorder._active = None

    @staticmethod
    def _hook(event, args):
        rec = Recorder._active
        if rec is None or event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = os.path.abspath(os.fsdecode(args[0]))
        if not os.path.normcase(path).startswith(rec.root):
            return
        rel = path[len(rec.root):].replace(os.sep, '/')
        mode, flags = args[1], args[2]
        writing = (any(c in mode for c in 'wax+') if isinstance(mode, str)
                   else bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
        if writing:
            rec.written.add(rel)
        elif rel not in rec.written:
            rec.read.add(rel)

    def unlisted(self):
        known = set(NOT_INPUTS) | set(collection_hashes.COLLECTION) | set(collection_hashes.FAN)
        return sorted(self.read - known)


# --- writing the list ---------------------------------------------------------------------------------------------------

def write(dumpdir, target=None):
    collection, fan, sizes = {}, {}, {}
    for root, _dirs, files in os.walk(dumpdir):
        for name in files:
            path = os.path.join(root, name)
            rel = os.path.relpath(path, dumpdir).replace(os.sep, '/')
            if rel not in NOT_INPUTS:
                (fan if rel.startswith('ds_fan/') else collection)[rel] = digest(path)
                with open(path, 'rb') as f:
                    data = f.read()
                if data[:4] == b' TPS' and not rel.startswith('ds_fan/') and table_end(data) is None:
                    sizes[rel] = len(data)
    target = target or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'collection_hashes.py')
    with open(target, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# -*- coding: utf-8 -*-\n"""File names and sha256 only, no game content. Written by\n'
                'python tools/collection_check.py --write DUMPDIR from a fresh extraction; see collection_check.py."""\n')
        for label, table in (('COLLECTION', collection), ('FAN', fan)):
            f.write('\n%s = {\n%s}\n' % (label, ''.join("    '%s': '%s',\n" % kv for kv in sorted(table.items()))))
        f.write('\n# sizes of the scripts whose own table cannot show that they were cut off\nSIZES = {\n%s}\n'
                % ''.join("    '%s': %d,\n" % kv for kv in sorted(sizes.items())))
        f.write("\nTABLE_SHA256 = '%s'\n" % table_digest(collection, fan, sizes))
    return len(collection), len(fan)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--write':
        raise SystemExit(__doc__)
    print('listed %d Collection files and %d fan ROM files' % write(sys.argv[2]))
