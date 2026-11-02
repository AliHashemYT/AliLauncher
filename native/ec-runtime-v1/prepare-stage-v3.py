"""Retain the rejected checker; require all60 files and the bound inventory qualification."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'native/gpu/window-delivery-v152'
def binding(p):
    p=p.resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def put(p,t):assert not p.exists();ast.parse(t);p.write_text(t)
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
old=HERE/'stage-v2.py';new=HERE/'stage-v3.py';t=old.read_text()
t=once(t,'len(runtime_targets)==59','len(runtime_targets)==60');t=once(t,'Exact fifty-nine Java runtime payloads required','Exact sixty Java runtime payloads required')
t=once(t,"HERE/'ec_gates.py'","HERE/'ec_gates-v2.py'")
t=once(t,"    report=read(REPORT)","    print('Validating152 exact package and full source bindings',flush=True)\n    report=read(REPORT)")
t=once(t,"    stb_gates=load(","    print('Validating152 preserved component gates and EC delta',flush=True)\n    stb_gates=load(")
t=once(t,"    index,index_path=freezer.freeze(out,report,rows,base)","    print('Freezing152 verified inputs; transfer follows',flush=True)\n    index,index_path=freezer.freeze(out,report,rows,base)")
put(new,t)
gate=HERE/'ec_gates.py';g=gate.read_text();anchor="    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'] and session['workerDeadlineSeconds']==120,'Lost release/deadline scope')"
g=once(g,anchor,'''    correction=artifact('ec-runtime-count-stage-correction-v1.json');verify(correction['failedRecipe']);verify(correction['selectedRecipe']);verify(correction['failedTrace']);require(correction['allExistingChecksRetained'] and not correction['packageChanged'] and correction['requiredRuntimePayloads']==60,'Missing stage-count correction')
    inventory=artifact('gpu-runtime-inventory-1.52-erratum.json');require(inventory['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.52.json') and inventory['package']==report['package'] and inventory['reportedRuntimeFileCount']==59 and inventory['actualRuntimeFileCount']==inventory['authoritativePayloadCount']==60 and report['runtimeLayout']['runtimeFileCount']==59 and not inventory['packageBytesChanged'] and not inventory['completedReportChanged'],'Unqualified stale external runtime summary')
    require('runtimeLayout' not in embedded and 'runtimeFileCount' not in embedded,'Unexpected embedded count summary')
    for group in inventory['actualInventories'].values():
        require(set(group)==set(report['runtimePayloads']),'Qualified inventory set mismatch')
        for name,row in group.items():
            verify(row);require((row['bytes'],row['sha256'])==(report['runtimePayloads'][name]['originalCompiledBinding']['bytes'],report['runtimePayloads'][name]['originalCompiledBinding']['sha256']),'Qualified inventory bytes mismatch')
    for row in inventory['inputs']:verify(row)
    path_correction=artifact('runtime-inventory-extraction-root-correction-v1.json');verify(path_correction['failedRecipe']);verify(path_correction['selectedRecipe']);require(not path_correction['checksRemoved'] and not path_correction['packageChanged'],'Inventory path correction changed validation')
'''+anchor)
put(HERE/'ec_gates-v2.py',g)
failed=ROOT/'artifacts/ec-stage-count-failure-1.52.txt';assert not failed.exists();failed.write_text('stage-v2.py execsession6894 exited1 at validate line218 before freeze/upload: ValueError: Exact fifty-nine Java runtime payloads required. Actual authoritative inventory contains60 files. No FTP connection or upload was reached.\n')
target=ROOT/'artifacts/ec-runtime-count-stage-correction-v1.json';assert not target.exists();value=dict(schema=1,status='corrected_checker_to_require_exact_sixty_runtime_payloads',recordedAtUtc=datetime.now(timezone.utc).isoformat(),failedRecipe=binding(old),failedTrace=binding(failed),selectedRecipe=binding(new),previousComponentGate=binding(gate),selectedComponentGate=binding(HERE/'ec_gates-v2.py'),inventoryQualification=binding(ROOT/'artifacts/gpu-runtime-inventory-1.52-erratum.json'),requiredRuntimePayloads=60,allExistingChecksRetained=True,packageChanged=False,failedAttemptReachedFtp=False,consoleTested=False,inputs=[binding(Path(__file__))],scope='Retains the original failed checker. New recipe requires all60 exact runtime targets, preserves every source/package/lifecycle gate and additionally validates the separate externally qualified summary count and both hashed actual inventories. Phase prints added; no runtime or package mutation.')
target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],stage=str(new))))
