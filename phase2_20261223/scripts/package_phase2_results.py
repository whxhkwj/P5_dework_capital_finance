#!/usr/bin/env python3
"""Package Phase 2 results (incl. canonical layer): manifest.json, SHA256SUMS.txt, zip."""
import hashlib, json, os, zipfile
BASE = '/home/user/p2_work/P5_work_20261222/phase2_20261223'
RES = os.path.join(BASE, 'results')
ZIP = os.path.join(RES, 'P5_phase2_summary_20261223.zip')

files = []
for dp, _, fns in os.walk(RES):
    for fn in fns:
        p = os.path.join(dp, fn)
        rel = os.path.relpath(p, BASE)
        if rel.endswith(('manifest.json', 'SHA256SUMS.txt', os.path.basename(ZIP))):
            continue
        files.append(rel)
files.sort()

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

entries = [dict(path=r, bytes=os.path.getsize(os.path.join(BASE, r)), sha256=sha(os.path.join(BASE, r))) for r in files]
json.dump(dict(phase='P5 Phase 2 (+canonical evaluation)', date='2026-12-23', root=BASE,
               files=[e for e in entries if not e['path'].startswith('results/figs/agents/')],
               agent_fig_files=sum(1 for e in entries if e['path'].startswith('results/figs/agents/'))),
          open(os.path.join(RES, 'manifest.json'), 'w'), indent=1, ensure_ascii=False)
with open(os.path.join(RES, 'SHA256SUMS.txt'), 'w') as f:
    for e in entries:
        f.write(f"{e['sha256']}  {e['path']}\n")

with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    for r in files + ['results/manifest.json', 'results/SHA256SUMS.txt']:
        z.write(os.path.join(BASE, r), r)
print('files', len(entries), 'zip', os.path.getsize(ZIP), sha(ZIP))
