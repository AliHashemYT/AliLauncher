"""Two-member VM delta: image-size gate and unmodified Zero interpreter at O3."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,shutil,subprocess,shlex
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/hotspot-world-o3-safe-v3.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/hotspot-world-o3-safe-v3')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('hotspot-game-direct-v1.json');session=read('gpu-java-window-build-1.62.json');image=read('java-minecraft-world-image-v3.json');bind(__file__)
 for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 assert old['hotspotArchive']==session['activeJvmArchive'];bind(old['hotspotArchive']['path'],old['hotspotArchive']);bind(image['runtimeImage']['path'],image['runtimeImage'])
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c
  if '-pie' in c:
   response=out/(n+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n');assert shlex.split(response.read_text())==parts;bind(response);execution=[c[0],'@'+str(response)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
  return r.stdout
 units=[dict(u) for u in old['units']];bytecode=next(u for u in units if Path(u['source']['path']).name=='bytecodeInterpreter.cpp');bind(bytecode['source']['path'],bytecode['source']);bind(bytecode['object']['path'],bytecode['object'])
 original=list(bytecode['command']);assert original.count('-O1')==1 and '-DPRODUCT' in original and '-DASSERT' not in original and '-DZERO' in original
 c=list(original);c[c.index('-O1')]='-O3';guards=['-fno-strict-aliasing','-fno-delete-null-pointer-checks','-fno-omit-frame-pointer'];c[1:1]=[g for g in guards if g not in c];obj=out/bytecode['member'];c[c.index('-o')+1]=str(obj);run(c,'compile-pinned-zero-interpreter-o3');bytecode.update(object=bind(obj),command=c,optimizationOnly=False,sourceUnchanged=True,compilerSafetyFlags=guards,log=commands[-1]['log'])
 template=list(next(row['command'] for row in old['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name.startswith('zero-hotspot-primitives')))
 previous=Path(template[template.index('-c')+1]);bind(previous);text=previous.read_text();a='const uint64_t pinned_image_bytes = '+str(old['imageGateBytes'])+'ULL;';assert text.count(a)==1
 src=out/'zero-hotspot-primitives-world.cpp';src.write_text(text.replace(a,'const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;'));bind(src)
 gateobj=out/'zero-hotspot-primitives.o';template[template.index('-c')+1]=str(src);template[template.index('-o')+1]=str(gateobj);run(template,'compile-new-exact-image-size-gate')
 archive=out/'libhotspot-zero-world-o3.a';shutil.copyfile(old['hotspotArchive']['path'],archive);run([LLVM/'llvm-ar.exe','rcs',archive,obj,gateobj],'replace-only-two-archive-members');bind(archive)
 parser_path=ROOT/'native/openjdk/build-zero-runtime.py';bind(parser_path);spec=importlib.util.spec_from_file_location('world_ar_member_audit',parser_path);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
 before=parser.archive_member_hashes(old['hotspotArchive']['path']);after=parser.archive_member_hashes(archive);changed=sorted(k for k in before if before[k]!=after.get(k));assert set(before)==set(after) and len(after)==510 and changed==sorted([bytecode['member'],'zero-hotspot-primitives.o'])
 link=list(next(c['command'] for c in session['commands'] if '-pie' in c['command']));assert link.count(old['hotspotArchive']['path'])==1;link[link.index(old['hotspotArchive']['path'])]=str(archive);elf=out/'vm-layout-link-only.elf';link[link.index('-o')+1]=str(elf)
 for s in link:
  if Path(s).is_file():bind(s)
 run(link,'strict-existing-session-layout-link');bind(elf)
 gateunit=next(u for u in units if u['member']=='zero-hotspot-primitives.o');gateunit.update(source=bind(src),object=bind(gateobj),command=template,log=next(r['log'] for r in commands if r['command']==template),exitCode=0)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')};result.update(status='strict_linked_image_gate_and_o3_zero_interpreter_candidate',outputDirectory=str(out),previousFeatureBuild=bind(ROOT/'artifacts/hotspot-game-direct-v1.json'),hotspotArchive=bind(archive),strictLink=bind(elf),runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],imageBuild=bind(ROOT/'artifacts/java-minecraft-world-image-v3.json'),units=units,bytecodeInterpreterOriginalCommand=original,bytecodeInterpreterOptimizedCommand=c,bytecodeInterpreterSourceUnchanged=True,imageGatePreviousSource=bind(previous),imageGateCurrentSource=bind(src),imageGateObject=bind(gateobj),preservedTargetMembers=508,changedTargetMembers=2,changedMembers=changed,archiveMemberHashes=after,jitEnabled=False,performanceImprovementMeasured=False,consoleTested=False,nativePlay=False,compilerSafetyFlags=guards,compilerContractSource=bind(ROOT/'.deps/openjdk17-bsd/make/autoconf/flags-cflags.m4'),previousUnshippedCandidate=bind(ROOT/'artifacts/hotspot-world-o3-v2.json'),sourceUnitInventoryMatchesBothReplacedMembers=True,onlyVmSourceChange='Image size literal only. Upstream interpreter source unchanged; O1 to O3 with pinned OpenJDK no-strict-aliasing, no-delete-null-pointer-checks and frame-pointer safeguards. Other feature/ABI flags preserved.',scope='Target compile, strict ABI link and all510 member comparison. No target execution or FPS gain claimed. Existing162 startup used only for link shape; final163 bootstrap/console regressions required.',commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),changed=changed,preserved=508)),flush=True)
if __name__=='__main__':main()
