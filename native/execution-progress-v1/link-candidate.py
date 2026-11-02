"""Preserve 1.64; link execution counters into a new unpublished derivative."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shlex,subprocess,shutil,importlib.util
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/execution-progress-linked-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
 reference=ROOT/'artifacts/execution-progress-reference-v1.json';ref=json.loads(reference.read_text(encoding='utf-8'));basepath=ROOT/'artifacts/hotspot-zero-fast-bits-v2.json';base=json.loads(basepath.read_text(encoding='utf-8'));sessionpath=ROOT/'artifacts/gpu-java-window-build-1.64.json';session=json.loads(sessionpath.read_text(encoding='utf-8'))
 assert bind(base['hotspotArchive']['path'])==base['hotspotArchive'];archive=out/'libhotspot-zero-progress.a';shutil.copyfile(base['hotspotArchive']['path'],archive)
 for row in ref['objects']:assert bind(row['path'])==row
 run([llvm/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in ref['units']]],'replace-only-two-zero-members')
 spec=importlib.util.spec_from_file_location('fastbitsbuilder',ROOT/'native/world-performance-v1/build-fastbits-v2.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
 old=builder.members(base['hotspotArchive']['path']);new=builder.members(archive);changed=sorted(k for k in old if old[k]!=new[k]);assert set(changed)=={'share-interpreter-zero-bytecodeInterpreter.o','zero-hotspot-primitives.o'} and len(new)==510
 native=json.loads((ROOT/'artifacts/native-performance-build-v164-v1.json').read_text(encoding='utf-8'));cmd=list(native['commands'][0]['command']);cmd[1:1]=['-I',str(HERE)];cmd[cmd.index('-c')+1]=str(HERE/'json_wrapper.c');obj=out/'json_wrapper.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-native-telemetry-wrapper')
 link=list(next(r['command'] for r in session['commands'] if Path(r['command'][0]).name=='ld.lld.exe'));assert link.count(base['hotspotArchive']['path'])==1;link[link.index(base['hotspotArchive']['path'])]=str(archive);elf=out/'progress-layout-link-only.elf';link[link.index('-o')+1]=str(elf);link[1:1]=[ref['objects'][0]['path'],str(obj),'--wrap=ps4java_native_performance_json'];run(link,'strict-link-native-observer')
 result=dict(schema=1,status='independent_native_execution_observer_strictly_linked_not_packaged',script=bind(__file__),reference=bind(reference),session=bind(sessionpath),baselineVm=bind(basepath),archive=bind(archive),elf=bind(elf),changedMembers=changed,preservedVmMembers=508,staticJniRowsChanged=False,nativeTelemetryWrapper=bind(obj),commands=commands,workingRuntimeChanged=False,consoleTested=False,packaged=False,scope='Unpublished layout-link candidate retains 1.64 identity and must receive a new build/run identity before delivery. Native 10-second sampler emits own-thread bytecode execution activity even if Java observer/render thread is blocked. No world progress or performance gain inferred.')
 target=ROOT/'artifacts/execution-progress-linked-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),preservedMembers=508,changedMembers=changed)))
if __name__=='__main__':main()
