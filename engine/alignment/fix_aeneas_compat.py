#!/usr/bin/env python3
"""fix_aeneas_compat.py -- idempotent post-install patch for `aeneas` on a
modern Python (3.12+) / numpy (2.x) environment.

`pip install aeneas` builds and imports fine on older stacks, but fails on
this project's actual environment for two reasons (both hit, both fixed,
during the real build/test of engine/alignment/align.py):

1. Runtime: aeneas/wavfile.py calls the binary form of `numpy.fromstring`,
   which numpy removed. The fix is `numpy.frombuffer` -- same effect.
2. Build-time: aeneas's setup.py imports `numpy.distutils.misc_util`, gone
   in numpy 2.x (and depends on stdlib `distutils`, gone in Python 3.12+).
   This only matters when *building* aeneas from source; a wheel install
   does not re-run setup.py's import, so this script does not need to touch
   it -- documented here only so the reason is on record if a future
   environment is forced to build from source and hits it again.

Run this once after `pip install aeneas` in any fresh environment:
    python3 engine/alignment/fix_aeneas_compat.py

Safe to re-run: it checks for the already-patched marker before editing.
"""
import re
import sys

try:
    import aeneas.wavfile as wavfile_module
except ImportError:
    print("[fix_aeneas_compat] aeneas is not installed -- run `pip install aeneas` first", file=sys.stderr)
    sys.exit(1)

path = wavfile_module.__file__

with open(path) as fh:
    src = fh.read()

pattern = re.compile(r"numpy\.fromstring\(([^)]*)\)")
matches = list(pattern.finditer(src))

if not matches and "numpy.frombuffer" in src:
    print(f"[fix_aeneas_compat] {path} already patched -- nothing to do")
    sys.exit(0)
if not matches:
    print(f"[fix_aeneas_compat] WARNING: no numpy.fromstring(...) call found in {path} -- "
          f"either already patched differently, or this aeneas version changed; "
          f"verify manually with: python3 -c \"import aeneas; from aeneas.tools import execute_task\"",
          file=sys.stderr)
    sys.exit(1)

new_src = pattern.sub(lambda m: f"numpy.frombuffer({m.group(1)})", src)
with open(path, "w") as fh:
    fh.write(new_src)

print(f"[fix_aeneas_compat] patched {len(matches)} call site(s) in {path}: "
      f"numpy.fromstring(binary mode) -> numpy.frombuffer")
print("[fix_aeneas_compat] verifying import...")

import importlib
importlib.reload(wavfile_module)
print("[fix_aeneas_compat] OK -- aeneas.wavfile imports and reloads cleanly")
