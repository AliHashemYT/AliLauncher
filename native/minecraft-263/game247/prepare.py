"""AliLauncher by AliHashemYT. Add bounded startup error reporting classes."""
import json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
def main():
    out=output('minecraft263-observer247');game=json.loads((ROOT/'artifacts/minecraft263-game-build-v246.json').read_text(encoding='utf8'))
    retained=json.loads((ROOT/'artifacts/minecraft263-observer-components-v245.json').read_text(encoding='utf8'))
    base=next(r['file'] for r in game['packaged'] if r['target']=='game263/boot.jar');assert bind(base['path'])==base
    proof=json.loads((ROOT/'artifacts/minecraft263-host-checks-v247.json').read_text(encoding='utf8'))
    for r in proof['sources']:assert bind(r['path'])==r
    assert proof['productionExceptionBoundaryExecuted'] and proof['realPublicDiscoveryHttps']
    classes=Path(proof['classes']);names=['org/alilauncher/port263/'+n+'.class' for n in ['StartupFailure247','NetworkStartup247']]
    with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    for n in names:
        assert n not in entries;data=(classes/n).read_bytes();assert int.from_bytes(data[6:8],'big')==69;entries[n]=data
    jar=out/'boot.jar'
    with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(base['path']) as a,zipfile.ZipFile(jar) as b:assert all(a.read(n)==b.read(n) for n in a.namelist() if not n.endswith('/'))
    report('minecraft263-observer-components-v247.json',dict(retained,directory=str(out),jar=bind(jar),baselineJar=base,addedClasses=names,existingBootClassesChanged=False,source=bind(HERE/'game247/NetworkStartup247.java'),failureReporterSource=bind(HERE/'game247/StartupFailure247.java'),hostProof=bind(ROOT/'artifacts/minecraft263-host-checks-v247.json'),status='bounded_failure_capture_built_not_console_verified',physicalPs4Tested=False))
if __name__=='__main__':main()
