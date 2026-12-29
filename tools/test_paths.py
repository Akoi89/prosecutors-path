#!/usr/bin/env python3
"""No tool may find the user's data (dump/, out/) from __file__.

In a frozen build __file__ lies in PyInstaller's unpack folder, while dump/ and out/ lie beside the exe: a path
built from __file__ works from source and stops a release exe halfway through a build (txtcut.py, step 5).
paths.work() is the only way to them. Data bundled with the tools (json, png beside the modules) stays
relative to __file__. No game files are needed.

Two checks:
  1. source scan: a value taken from __file__ may not be joined with 'dump' or 'out', nor climb out of tools/.
  2. pretend to be frozen and import the modules the build reads dump/ through: their paths must lie beside
     the exe.
"""
import ast
import glob
import importlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = ('paths.py', 'test_paths.py')
# source-only lines that look at the repository itself, never at the user's data
ALLOWED = {('build.py', '.github')}
# whole functions whose job is to look next to the tools' own files (the build's own check for this mistake)
ALLOWED_FUNCTIONS = {('build.py', 'misplaced_paths')}
DATA_DIRS = ('dump', 'out')


def _names(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _strings(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _dirnames(node, depth):
    """How many folders above the file the expression climbs (dirname calls and '..' parts)."""
    if isinstance(node, ast.Call):
        fn = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
        args = node.args
        if fn == 'dirname' and args:
            return _dirnames(args[0], depth) + 1
        if fn == 'join' and args:
            return _dirnames(args[0], depth) + sum(s.count('..') for a in args[1:] for s in _strings(a))
        if args:
            return _dirnames(args[0], depth)
        return 0
    if isinstance(node, ast.Name):
        if node.id == '__file__':
            return 0
        return depth.get(node.id, 0)
    return max([_dirnames(c, depth) for c in ast.iter_child_nodes(node)] or [0])


def scan(src, name):
    """[(line, why)] for the faulty expressions of one module."""
    tree = ast.parse(src)
    depth = {}                       # variable taken from __file__ -> folders climbed (1 = tools/)
    assigns = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Assign)), key=lambda n: n.lineno)
    for _ in range(3):
        for a in assigns:
            used = _names(a.value)
            if '__file__' not in used and not used & set(depth):
                continue
            d = _dirnames(a.value, depth)
            for t in a.targets:
                if isinstance(t, ast.Name):
                    depth[t.id] = d
    found, allowed = {}, set()
    for f in ast.walk(tree):
        if isinstance(f, ast.FunctionDef) and (name, f.name) in ALLOWED_FUNCTIONS:
            allowed.update(range(f.lineno, f.end_lineno + 1))
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('join', 'dirname')):
            continue
        used = _names(n)
        if '__file__' not in used and not used & set(depth):
            continue
        strings = _strings(n)
        if any(base == name and s in strings for base, s in ALLOWED):
            allowed.add(n.lineno)           # and the dirname() inside it
        parts = [p for s in strings for p in s.replace('\\', '/').split('/')]
        if any(p in DATA_DIRS for p in parts):
            found[n.lineno] = 'data folder found from __file__'
        elif _dirnames(n, depth) >= 2:
            found[n.lineno] = 'climbs out of tools/ from __file__'
    return sorted((k, v) for k, v in found.items() if k not in allowed)


BAD = (
    "_R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nS = os.path.join(_R, 'dump', 'x')\n",
    "H = os.path.dirname(os.path.abspath(__file__))\nS = os.path.join(os.path.dirname(H), 'dump')\n",
    "P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')\nos.chdir(P)\n",
    "S = os.path.join(os.path.dirname(__file__), '..', 'dump', 'x')\n",
    "H = os.path.dirname(__file__)\nS = os.path.join(H, 'dump/ds_fan')\n",
)
GOOD = (
    "H = os.path.dirname(os.path.abspath(__file__))\nJ = os.path.join(H, 'map_font.json')\n",
    "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nS = work('dump', 'x')\n",
)

# module -> the names that must lie beside the exe
RUNTIME = {'txtcut': ('SRC', 'LOC'), 'rowfold': ('_FAN_SPT',)}


def frozen_paths():
    bad = []
    for m in sorted(RUNTIME):
        importlib.import_module(m)       # their imports read bundled data: load those from source first
    keep = (getattr(sys, 'frozen', None), getattr(sys, '_MEIPASS', None), sys.executable)
    exe_dir = os.path.join(tempfile.gettempdir(), 'gk2_pretend_exe')
    sys.frozen, sys._MEIPASS = True, os.path.join(tempfile.gettempdir(), 'gk2_pretend_bundle')
    sys.executable = os.path.join(exe_dir, 'gk2port.exe')
    try:
        for m in ['paths'] + sorted(RUNTIME):
            sys.modules.pop(m, None)
        for m, names in sorted(RUNTIME.items()):
            mod = importlib.import_module(m)
            for n in names:
                p = os.path.abspath(getattr(mod, n))
                if not p.startswith(os.path.abspath(exe_dir) + os.sep):
                    bad.append('%s.%s is %s, not under the exe folder' % (m, n, p))
    finally:
        sys.executable = keep[2]
        del sys.frozen, sys._MEIPASS
        for m in ['paths'] + sorted(RUNTIME):
            sys.modules.pop(m, None)
    return bad


def main():
    for src in BAD:
        assert scan(src, 'planted.py'), 'the scan misses %r' % src
    for src in GOOD:
        assert not scan(src, 'planted.py'), 'the scan flags %r' % src
    tools = sys.argv[1] if len(sys.argv) > 1 else HERE      # another copy of tools/ to check
    bad, n = [], 0
    for path in sorted(glob.glob(os.path.join(tools, '*.py'))):
        name = os.path.basename(path)
        if name in SKIP or name.startswith('test_'):
            continue
        n += 1
        with open(path, encoding='utf-8-sig') as f:
            bad += ['%s:%d %s' % (name, line, why) for line, why in scan(f.read(), name)]
    assert n > 50, 'only %d modules scanned' % n
    if tools == HERE:
        sys.path.insert(0, HERE)
        bad += frozen_paths()
    for b in bad:
        print('BAD ' + b)
    if bad:
        return 1
    print('OK: %d modules, none finds dump/ or out/ from __file__' % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
