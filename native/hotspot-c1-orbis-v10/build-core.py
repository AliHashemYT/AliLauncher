"""Future full rebuild entry point with mandatory AMD64 source filtering.

The delivered 1.70 archive uses verified member removal without recompiling
unchanged units. This builder prevents recurrence in future full recompiles.
"""
from pathlib import Path
from source_policy import amd64_source
ROOT=Path(__file__).resolve().parents[2]
old=ROOT/'native/hotspot-c1-orbis-v5/build-core.py'
text=old.read_text(encoding='utf-8')
text=text.replace('hotspot-c1-orbis-core-v5','hotspot-c1-orbis-core-v10')
anchor=' def compile(u):'
assert text.count(anchor)==1
text=text.replace(anchor," units=[u for u in units if amd64_source(u['source'])]\n reusable=[u for u in reusable if amd64_source(u['source']['path'])]\n assert all(amd64_source(u['source']) for u in units)\n"+anchor)
assert 'units=[u for u in units if amd64_source' in text
exec(compile(text,str(__file__),'exec'))
