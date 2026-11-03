"""AliLauncher by AliHashemYT. Add one original required-network startup class."""
import json,sys,zipfile,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
previous=runpy.run_path(str(HERE/'game244/prepare.py'),run_name='derive245')
WRAPS=previous['WRAPS']
def includes():return previous['includes']()+[str(HERE/'game245')]
def main():
    out=output('minecraft263-observer245');game=json.loads((ROOT/'artifacts/minecraft263-game-build-v244.json').read_text());base=next(r['file'] for r in game['packaged'] if r['target']=='game263/boot.jar');assert bind(base['path'])==base
    host=json.loads((ROOT/'artifacts/minecraft263-host-checks-v245.json').read_text());assert host['realPublicDiscoveryHttps'] and host['scheduledLinkageErrorReadinessHangReproduced']
    source=HERE/'game245/NetworkStartup245.java';klass=Path(host['classes'])/'org/alilauncher/port263/NetworkStartup245.class';assert int.from_bytes(klass.read_bytes()[6:8],'big')==69
    with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    name='org/alilauncher/port263/NetworkStartup245.class';assert name not in entries;entries[name]=klass.read_bytes();jar=out/'boot.jar'
    with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(base['path']) as a,zipfile.ZipFile(jar) as b:assert all(a.read(n)==b.read(n) for n in a.namelist() if not n.endswith('/'))
    report('minecraft263-observer-components-v245.json',dict(schema=1,status='real_public_discovery_gate_built_not_console_verified',directory=str(out),jar=bind(jar),baselineJar=base,addedClasses=[name],existingBootClassesChanged=False,source=bind(source),boundarySource=bind(HERE/'game244/native_boundaries.c'),windowBoundarySource=bind(HERE/'game244/window_boundaries.c'),wrapSymbols=WRAPS,hostProof=bind(ROOT/'artifacts/minecraft263-host-checks-v245.json'),worldsTouched=False,gameDeadlineAdded=False,physicalPs4Tested=False))
if __name__=='__main__':main()
