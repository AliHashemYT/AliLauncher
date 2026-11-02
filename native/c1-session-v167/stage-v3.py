"""Upload completed package inputs while the separate host failure fixture finishes."""
from pathlib import Path
text=Path(__file__).with_name('stage-v2.py').read_text(encoding='utf-8')
old="directories=list((ROOT/'native').glob('hotspot-c1-*'))+"
new="directories=[p for p in (ROOT/'native').glob('hotspot-c1-*') if p.name!='hotspot-c1-negative-v8']+"
assert text.count(old)==1;text=text.replace(old,new)
# The unfinished negative-test fixture is not a consumed package input. It is
# bound later by the final handoff index, once its exact-code tests complete.
exec(compile(text,str(__file__),'exec'))
