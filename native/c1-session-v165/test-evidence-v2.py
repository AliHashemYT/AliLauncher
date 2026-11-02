"""A positive bounded elapsed time is valid; only corrupt the exact fields."""
from pathlib import Path
text=Path(__file__).with_name('test-evidence.py').read_text(encoding='utf-8')
old='     if type(corrupt)==type(value) and corrupt==value:continue'
new=old+'\n     if key=="elapsedNs" and type(corrupt) is int and 0<corrupt<180_000_000_000:continue'
assert text.count(old)==1;text=text.replace(old,new)
exec(compile(text,str(__file__),'exec'))
