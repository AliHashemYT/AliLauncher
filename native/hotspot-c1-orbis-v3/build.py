"""C1 slice v3: correct the libc header ordering; preserve failed v1/v2."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
original=ROOT/'native/hotspot-c1-orbis-v2/build.py'
text=original.read_text(encoding='utf-8')
text=text.replace('hotspot-c1-orbis-v2','hotspot-c1-orbis-v3').replace('hotspot-c1-orbis-slice-v2.json','hotspot-c1-orbis-slice-v3.json')
exec(compile(text,str(__file__),'exec'))
