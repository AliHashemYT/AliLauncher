"""Use the actual 1.63 integration link and its complete profiler/I/O objects."""
from pathlib import Path
source=Path(__file__).with_name('build.py');text=source.read_text(encoding='utf-8')
text=text.replace('hotspot-c1-validation-v3.json','hotspot-c1-validation-v4.json')
old=" link=list(c1['commands'][-1]['command']);"
new=" link=list(next(r['command'] for r in old['commands'] if Path(r['command'][0]).name=='ld.lld.exe'));archives=[v for v in link if Path(v).name.startswith('libhotspot') and v.endswith('.a')];assert len(archives)==1;link[link.index(archives[0])]=c1['archive']['path'];"
assert text.count(old)==1;text=text.replace(old,new)
text=text.replace('c1-standalone-build-1.65-v1.json','c1-standalone-build-1.65-v3.json')
exec(compile(text,str(__file__),'exec'))
