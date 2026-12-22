# -*- coding: utf-8 -*-
"""Write SHA256SUMS.txt for all p2_global deliverables (excluding the sums file)."""
import os, hashlib

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ["outputs", "figs", "logs", "scripts"]
EXCLUDE = {"SHA256SUMS.txt"}

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

entries = []
for t in TARGETS:
    d = os.path.join(BASE, t)
    for root, _, files in os.walk(d):
        for fn in sorted(files):
            if fn in EXCLUDE or fn.endswith(".pyc"):
                continue
            p = os.path.join(root, fn)
            entries.append((os.path.relpath(p, BASE), sha256(p)))
# params.json / report.md at base level
for fn in ["params.json", "report.md"]:
    p = os.path.join(BASE, fn)
    if os.path.exists(p):
        entries.append((fn, sha256(p)))

entries.sort()
with open(os.path.join(BASE, "SHA256SUMS.txt"), "w") as f:
    for rel, h in entries:
        f.write(f"{h}  {rel}\n")
print(f"SHA256SUMS.txt written: {len(entries)} entries")
