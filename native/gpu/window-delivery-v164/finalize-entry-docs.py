"""Complete mutable entry documents with explicit UTF8; delivered inputs stay immutable."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[3]
r=json.loads((ROOT/'artifacts/gpu-window-delivery-1.64.json').read_text(encoding='utf-8'))
assert r['transferVerified']is True
index=json.loads(Path(r['preservationIndex']['path']).read_text(encoding='utf-8'));frozen={Path(x['originalPath']).resolve()for x in index['files']}
for p in(ROOT/'README.md',ROOT/'docs/agent-handoff.md'):assert p.resolve()not in frozen
path=ROOT/'README.md';t=path.read_text(encoding='utf-8');t=t.replace('**Current: 1.63 cursor confirmed; performance bundle 1.64 built, delivery validation in progress.**','**Current: 1.63 cursor confirmed; bounded performance1.64 uploaded and fully verified.**');t=t.replace('See [1.64 build and bounds]','See [1.64 delivery and manual test](docs/native-minecraft-performance-1.64-delivery.md),\n[1.64 build and bounds]');path.write_text(t,encoding='utf-8')
path=ROOT/'docs/agent-handoff.md';t=path.read_text(encoding='utf-8');t=t.replace('## Current: 1.63 measured; bounded performance1.64 built, package validation pending','## Current: 1.63 measured; bounded performance1.64 uploaded and full-file verified');t=t.replace('164 actual session artifacts/', 'Read native-minecraft-performance-1.64-delivery.md and artifacts/minecraft-performance-delivery-1.64.json. PackageSHA '+r['package']['sha256']+'. Await manual test; retrieve with record-v2.py.\n\n164 actual session artifacts/');path.write_text(t,encoding='utf-8')
print('Mutable README and handoff completed; delivered sources/receipts preserved.')
