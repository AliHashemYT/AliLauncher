"""Prepare154 tooling; only observer metadata and identity extend153 contracts."""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'native/gpu/window-delivery-v153';NEW=ROOT/'native/gpu/window-delivery-v154'
FIELDS=('phaseTraceReference','phaseTraceSource','phaseTraceObject','phaseTracePreviousSession','phaseTracePreviousCapture','phaseTracePatch','phaseTracePolicy')

def put(path,text):
    assert not path.exists(),path;path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix=='.py':ast.parse(text)
    path.write_text(text)

def once(text,before,after):
    assert text.count(before)==1,(before,text.count(before));return text.replace(before,after)

def current(text):return text.replace('1.53','1.54').replace('v153','v154')

for folder in ('native/gpu/audio-v153','native/gpu/elf-fast-v153'):
    for path in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v153','v154')/path.name,current(path.read_text()))
put(ROOT/'native/gpu/stb-runtime-v154/test-session-link.py',current((ROOT/'native/gpu/stb-runtime-v153/test-session-link.py').read_text()))
for name in ('package.py','stage.py','record.py','schema-reference.py'):
    text=current((OLD/name).read_text())
    if name=='package.py':
        text=once(text,'require, binding = base.require, base.binding','MINECRAFT_FIELDS += '+repr(FIELDS)+'\nrequire, binding = base.require, base.binding')
        text=once(text,"for folder in ('native/tls-loopback-v1'","for folder in ('native/phase-trace-v1','native/tls-loopback-v1'")
    elif name=='stage.py':
        text=text.replace('tls_gates.py','phase_gates.py').replace('freeze_152.py','freeze_153.py').replace('ancestor152','ancestor153')
    elif name=='record.py':
        start=text.index("    for key in ('runtimeImageBuild'");end=text.index(':\n',start);text=text[:end]+' + '+repr(FIELDS)+text[end:]
    put(NEW/name,text)
text=(OLD/'freeze_152.py').read_text().replace('1.52','1.53').replace('v152','v153').replace('new1.53 input','new1.54 input');put(NEW/'freeze_153.py',text)
text=(OLD/'test-freeze-152.py').read_text().replace('freeze_152.py','freeze_153.py').replace('ancestor152','ancestor153').replace('1.52','1.53').replace('gpu-freeze-reference-1.53-ancestor153','gpu-freeze-reference-1.54-ancestor153');put(NEW/'test-freeze-153.py',text)
for name in ('test-receipt.py','test-network-receipt.py','test-ec-receipt.py'):
    put(ROOT/'native/phase-trace-v1'/name,current((ROOT/'native/tls-loopback-v1'/name).read_text()))
for path in (ROOT/'native/tls-evidence-v153').glob('*.py'):
    text=current(path.read_text())
    if path.name=='record-qualification.py':
        text=text.replace("'native/gpu/window-delivery-v154/tls_gates.py'","'native/gpu/window-delivery-v154/phase_gates.py'")
        text=text.replace("'artifacts/tls-final-reference-v154.json'","'artifacts/phase-final-reference-v154.json'")
        anchor="        'artifacts/gpu-window-console-1.52-success.json',"
        text=once(text,anchor,anchor+"\n        'artifacts/gpu-window-console-1.53-partial.json',\n        'artifacts/phase-trace-reference-v1.json',")
    put(ROOT/'native/phase-evidence-v154'/path.name,text)
print('Prepared154 receiver/packaging/staging and retained TLS/EC/network checks.')
