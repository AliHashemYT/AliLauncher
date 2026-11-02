"""Preserve a host wrapper include failure; compile against the real SDK types."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def binding(path):
    path=Path(path).resolve();raw=path.read_bytes()
    return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

source=HERE/'build-reference.py';target=HERE/'build-reference-v2.py'
log=Path('D:/PS4-Java-Builds/network-prerequisites-reference-v2/run-20261020T052536233472Z/compile-production-session.log')
record=ROOT/'artifacts/network-setup-host-wrapper-failed-v2.json'
assert not target.exists() and not record.exists() and "unknown type name 'int32_t'" in log.read_text()
record.write_text(json.dumps(dict(schema=1,status='host_wrapper_compile_failed_missing_sdk_type_include',
    recipe=binding(source),log=binding(log),productionSourceChanged=False,consoleTested=False),indent=2)+'\n')
text=source.read_text();anchor='#include <jni.h>\n#include <stdio.h>'
assert text.count(anchor)==1;text=text.replace(anchor,'#include <jni.h>\n#include <orbis/Net.h>\n#include <stdio.h>')
anchor='    inputs={};commands=[]';assert text.count(anchor)==1
text=text.replace(anchor,anchor+'\n')
anchor="    for p in [__file__,HERE/'NetworkPrerequisitesProbe.java'"
assert text.count(anchor)==1
text=text.replace(anchor,"    bind(HERE/'build-reference.py');bind(ROOT/'artifacts/network-setup-host-wrapper-failed-v2.json')\n"+anchor)
target.write_text(text)
print(str(target))
