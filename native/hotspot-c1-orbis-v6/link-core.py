"""Strict link audit of the separate C1 VM; no missing-symbol suppression."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,subprocess,shlex,shutil
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-link-v6')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
  log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));return r
 bp=ROOT/'artifacts/hotspot-world-o3-safe-v3.json';base=json.loads(bp.read_text(encoding='utf-8'))
 cp=ROOT/'artifacts/hotspot-c1-orbis-core-v5.json';core=json.loads(cp.read_text(encoding='utf-8'))
 spec=importlib.util.spec_from_file_location('corebuilder',ROOT/'native/hotspot-c1-orbis-v5/build-core.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
 objects=[r['object'] for r in core['units'] if not r['exitCode']]+core['reusedX86Objects']
 for row in objects:assert bind(row['path'])==row
 # This assembly implements a plain SysV jump pair; it has no VM frame layout.
 old=next(u for u in base['units'] if u['member']=='orbis_zero_sigjmp-asm.o');cmd=list(old['command']);obj=out/'orbis_zero_sigjmp-asm.o';cmd[cmd.index('-o')+1]=str(obj);assert run(cmd,'compile-owned-jump-assembly').returncode==0;objects.append(bind(obj))
 forward=base['extraCpuForwarders'];flags=builder.flags_for(next(u['command'] for u in base['units'] if u['member']=='zero-hotspot-primitives.o'));obj=out/'management_cpu_forwarders.o';assert run(flags+['-c',forward['source']['path'],'-o',obj],'compile-x86-management-forwarders').returncode==0;objects.append(bind(obj))
 verify=json.loads((ROOT/'artifacts/legacy-verifier-reference-v1.json').read_text(encoding='utf-8'));assert bind(verify['targetObject']['path'])==verify['targetObject'];objects.append(verify['targetObject'])
 archive=out/'libhotspot-orbis-c1-candidate.a';assert run([llvm/'llvm-ar.exe','rcs',archive,*[r['path'] for r in objects]],'archive-separate-x86-vm').returncode==0
 link=list(next(r['command'] for r in base['commands'] if Path(r['command'][0]).name=='ld.lld.exe'));assert link.count(base['hotspotArchive']['path'])==1;link[link.index(base['hotspotArchive']['path'])]=str(archive);elf=out/'c1-layout-link-only.elf';link[link.index('-o')+1]=str(elf);link+=['--error-limit=0'];result=run(link,'strict-link-c1-vm')
 report=dict(schema=1,status='separate_x86_c1_strict_link_attempt',script=bind(__file__),core=bind(cp),zeroAncestor=bind(bp),objects=objects,archive=bind(archive),strictLinkCode=result.returncode,commands=commands,zeroLayoutVmObjectsReused=False,workingRuntimeChanged=False,c1JavaMethodExecuted=False,ps4C1Verified=False,publicDistributionReady=False)
 if result.returncode==0:report['elf']=bind(elf)
 target=ROOT/'artifacts/hotspot-c1-orbis-link-v6.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),objects=len(objects),strictLinkCode=result.returncode,log=str(out/'strict-link-c1-vm.log'))))
if __name__=='__main__':main()
