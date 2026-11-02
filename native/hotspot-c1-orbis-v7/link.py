"""Add upstream C1 GC barriers/amd64 assembly/stack code and strictly link."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shlex,subprocess,shutil,importlib.util
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-link-v7')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));return r
 ancestor=ROOT/'artifacts/hotspot-c1-orbis-link-v6.json';old=json.loads(ancestor.read_text(encoding='utf-8'))
 base=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text(encoding='utf-8'));spec=importlib.util.spec_from_file_location('corebuilder',ROOT/'native/hotspot-c1-orbis-v5/build-core.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
 flags=builder.flags_for(next(u['command'] for u in base['units'] if u['member']=='zero-hotspot-primitives.o'))
 source=ROOT/'.deps/openjdk17-bsd/src/hotspot';objects=[];units=[]
 files=sorted((source/'share/gc/shared/c1').glob('*.cpp'))+[HERE/'stack-and-map.cpp']
 for src in files:
  obj=out/(src.stem+'.o');cmd=flags+['-c',str(src),'-o',str(obj)];r=run(cmd,'compile-'+src.stem);assert not r.returncode,str(out/(('compile-'+src.stem)+'.log'));objects.append(bind(obj));units.append(dict(source=bind(src),object=bind(obj)))
 for name in ['bsd_x86_64.S','safefetch_bsd_x86_64.S']:
  src=source/'os_cpu/bsd_x86'/name;obj=out/(src.stem+'.o');r=run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-fPIC','-c',src,'-o',obj],'assemble-'+src.stem);assert not r.returncode;objects.append(bind(obj));units.append(dict(source=bind(src),object=bind(obj)))
 assert bind(old['archive']['path'])==old['archive'];archive=out/'libhotspot-orbis-c1-candidate.a';shutil.copyfile(old['archive']['path'],archive);assert run([llvm/'llvm-ar.exe','rcs',archive,*[r['path'] for r in objects]],'append-real-implementations').returncode==0
 link=list(old['commands'][-1]['command']);assert link.count(old['archive']['path'])==1;link[link.index(old['archive']['path'])]=str(archive);elf=out/'c1-layout-link-only.elf';link[link.index('-o')+1]=str(elf);r=run(link,'strict-link-c1-vm')
 report=dict(schema=1,status='separate_x86_c1_vm_strict_link_result',script=bind(__file__),prepare=bind(HERE/'prepare.py'),ancestor=bind(ancestor),units=units,archive=bind(archive),commands=commands,strictLinkCode=r.returncode,missingSymbolsSuppressed=False,fakeSuccessfulStubsAdded=False,zeroVmChanged=False,c1JavaMethodExecuted=False,ps4C1Verified=False,publicDistributionReady=False)
 if not r.returncode:report['elf']=bind(elf)
 target=ROOT/'artifacts/hotspot-c1-orbis-link-v7.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),strictLinkCode=r.returncode,log=str(out/'strict-link-c1-vm.log'))))
if __name__=='__main__':main()
