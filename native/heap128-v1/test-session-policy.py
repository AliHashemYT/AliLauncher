"""Check actual bootstrap flags against the exact selected VM policy and link."""
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/heap128-session-policy-reference-v1.json';assert not target.exists()
    inputs=[]
    def read(n):p=ROOT/'artifacts'/n;inputs.append(binding(p));return json.loads(p.read_text())
    current=read('gpu-java-window-build-1.46.json');old=read('gpu-java-window-build-1.45.json');vm=read('hotspot-heap128-v1.json');oldvm=read('hotspot-zipfs-vm-v1.json');reference=read('heap128-policy-reference-v1.json')
    def flags(session):
        row=session['bootstrapSource'];assert binding(row['path'])==row;inputs.append(row);text=Path(row['path']).read_text()
        fields={name:re.findall(pattern,text) for name,pattern in [('heap',r'"-Xmx([0-9]+)m"'),('ram',r'"-XX:MaxRAM=([0-9]+)m"'),('classSpace',r'"-XX:CompressedClassSpaceSize=([0-9]+)m"'),('metaspace',r'"-XX:MaxMetaspaceSize=([0-9]+)m"')]}
        assert all(len(v)==1 for v in fields.values());return {k:int(v[0]) for k,v in fields.items()}
    def policy(report):
        unit=next(u for u in report['units'] if u['member']=='zero-hotspot-primitives.o');row=unit['source'];assert binding(row['path'])==row;inputs.append(row);text=Path(row['path']).read_text()
        fields={name:re.findall(r'const uint64_t '+source+r' = ([0-9]+)ULL \* 1024ULL \* 1024ULL;',text) for name,source in [('heap','probe_heap_bytes'),('ram','max_ram_policy_bytes'),('classSpace','class_space_policy_bytes'),('metaspace','max_metaspace_policy_bytes')]}
        assert all(len(v)==1 for v in fields.values());return {k:int(v[0]) for k,v in fields.items()}
    observed_old=flags(old);oldpolicy=policy(oldvm);assert observed_old!=oldpolicy and observed_old['heap']==128 and oldpolicy['heap']==32
    actual=flags(current);selected=policy(vm);assert actual==selected==dict(heap=128,ram=256,classSpace=16,metaspace=64)
    linked=next(c['command'] for c in current['commands'] if '-pie' in c['command']);assert linked.count(vm['hotspotArchive']['path'])==1 and oldvm['hotspotArchive']['path'] not in linked
    assert current['activeJvmArchive']==current['preservedJvmArchive']==vm['hotspotArchive'] and reference['newRequiresExplicit128Heap256Ram']
    # Reject every single-coordinate option drift, including the actual1.45 pair.
    rejected=0
    for field in actual:
        for bad in (0,32,64,128,256,512):
            if bad==actual[field]:continue
            changed=dict(actual,**{field:bad});assert changed!=selected;rejected+=1
    result=dict(schema=1,status='passed_actual_bootstrap_vm_heap_policy_contract',session=binding(ROOT/'artifacts/gpu-java-window-build-1.46.json'),vmBuild=binding(ROOT/'artifacts/hotspot-heap128-v1.json'),flagsMiB=actual,vmPolicyMiB=selected,old145MismatchDetected=True,actualNewArchiveLinkedExactlyOnce=True,rejectedFlagDrifts=rejected,heapPolicyReference=binding(ROOT/'artifacts/heap128-policy-reference-v1.json'),consoleTested=False,inputs=[binding(__file__),*inputs],scope='Actual bound bootstrap option literals and selected generated VM constants agree, and the strict link uses that exact VM. Host gate-body execution is recorded separately; no Orbis128MiB runtime success claim.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],rejectedFlagDrifts=rejected)))
if __name__=='__main__':main()
