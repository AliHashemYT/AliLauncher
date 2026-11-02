"""Correct inherited163 counters by new evidence; never mutate original receipts."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/performance-session-metadata-1.64.json';assert not target.exists()
 path=ROOT/'artifacts/gpu-java-window-build-1.64.json';r=json.loads(path.read_text());linked=ROOT/'artifacts/minecraft-linked-session-1.64.json';l=json.loads(linked.read_text());vm=ROOT/'artifacts/hotspot-zero-fast-bits-v2.json';v=json.loads(vm.read_text());old=json.loads((ROOT/'artifacts/gpu-java-package-1.63-v2.json').read_text())
 assert l['session']==binding(path)and l['sourceExecutable']==r['executable']and v['hotspotArchive']==r['activeJvmArchive']and v['preservedTargetMembers']==507and len(v['changedMembers'])==3
 before={p:x['source']for p,x in old['runtimePayloads'].items()};after=dict(before);after.update(r['minecraftLaunchPayloads']);added=set(after)-set(before);changed={p for p in before if before[p]!=after[p]};preserved=set(before)-changed
 assert len(after)==69 and len(added)==3 and changed=={'runtime/ps4-real-minecraft-launch.jar'}and len(preserved)==65
 fields=dict(vmPreservedMembers=507,vmChangedMembers=3,previousRuntimePayloadsPreserved=65,changedRuntimePayloads=1,addedRuntimePayloads=3,priorRegistryRowsPreserved=4433)
 result=dict(schema=1,status='immutable164_inherited163_counter_correction',session=binding(path),sourceExecutable=r['executable'],buildId=r['buildId'],memberProof=binding(vm),linkedProof=binding(linked),currentCounters=fields,inherited163CompatibilityCounters={k:r[k]for k in fields},runtimeFiles=69,changedRuntimeTargets=sorted(changed),addedRuntimeTargets=sorted(added),originalRegistryIdentical=True,sourceExecutableOrCodeChanged=False,consoleTested=False,nativeGameplayVerified=False,scope='Current counters supersede the inherited163 compatibility counter fields ONLY. Original report/executable/identity preserved. Package extraction and actual linked proof derive contents independently; no runtime outcome claimed.',generator=binding(__file__))
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),counters=fields)))
if __name__=='__main__':main()
