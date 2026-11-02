"""Change only optional BO VA alignment promotion; retain the physical 2.02 driver fixes."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shlex,os,hashlib,shutil
target=ROOT/'artifacts/launcher-vm-align-2.03-v1.json';assert not target.exists()
old=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
baseline=ROOT/'artifacts/launcher-gpu-va-2.02-v1.json';prior=json.loads(baseline.read_text());oldar=Path(prior['archive']['path']);assert bind(oldar)==prior['archive']
row=next(r for r in json.loads((old/'compile_commands.json').read_text(encoding='utf-8'))if r['file'].endswith('/radv_amdgpu_bo.c'))
out=Path('G:/OrbisCraft-Builds/launcher-vm-align-2.18')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
upstream=(old/row['file']).resolve();s=upstream.read_text(encoding='utf-8')
needle='''   unsigned virt_alignment = alignment;
   if (size >= ws->info.pte_fragment_size)
      virt_alignment = MAX2(virt_alignment, ws->info.pte_fragment_size);'''
body_start=s.index('radv_amdgpu_winsys_bo_create(')
assert s[body_start:].count(needle)==1
replacement='''#if defined(__PS4__)
   unsigned virt_alignment = oc_orbis_vm_alignment(alignment, getpagesize());
   static int alignment_policy_logged;
   if (p_atomic_cmpxchg(&alignment_policy_logged, 0, 1) == 0)
      mesa_logw("orbis-vm-align: optional Linux PTE-fragment promotion disabled; mappingPage=%u explicitResourceAlignmentPreserved=true", (unsigned)getpagesize());
#else
'''+needle+'''
#endif'''
s=s[:body_start]+s[body_start:].replace(needle,replacement,1)
s=s.replace('#include "radv_amdgpu_bo.h"','#include "radv_amdgpu_bo.h"\n#include "gpu_vm_alignment.h"')
source=HERE/'radv_amdgpu_bo.c'
if source.exists():assert source.read_text(encoding='utf-8')==s,'Existing candidate source differs'
else:source.write_text(s,encoding='utf-8')
commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
def compile(origin,obj,label):
 c=shlex.split(row['command']);c[c.index('-o')+1]=str(obj)
 if origin:c[c.index('-c')+1]=str(origin)
 c=[x for x in c if x!='-MD']
 for flag in ['-MF','-MQ']:i=c.index(flag);del c[i:i+2]
 c[1:1]=['-I',str(HERE),'-I',str(upstream.parent)]
 r=subprocess.run(c,cwd=old,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
compile(None,out/'baseline-radv_amdgpu_bo.c.o','reproduce-original-BO-object')
originalBytes=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,'winsys_amdgpu_radv_amdgpu_bo.c.o'])
assert (out/'baseline-radv_amdgpu_bo.c.o').read_bytes()==originalBytes,'Presumed BO source does not reproduce the consumed object'
obj=out/'winsys_amdgpu_radv_amdgpu_bo.c.o';compile(source,obj,'compile-Orbis-required-alignment-only')
newar=out/oldar.name;shutil.copyfile(oldar,newar);newar.chmod(0o666);subprocess.run([LLVM/'llvm-ar.exe','r',newar,obj],check=True)
members=subprocess.check_output([LLVM/'llvm-ar.exe','t',oldar],text=True).splitlines();assert members==subprocess.check_output([LLVM/'llvm-ar.exe','t',newar],text=True).splitlines()
kept=[m for m in members if m!=obj.name];unchanged=[]
for i in range(0,len(kept),64):
 batch=kept[i:i+64];a=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,*batch]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',newar,*batch]);assert a==b;unchanged.append(dict(members=batch,sha256=hashlib.sha256(a).hexdigest()))
target.write_text(json.dumps(dict(schema=1,outputDirectory=str(out),baseline=bind(baseline),baselineArchive=bind(oldar),archive=bind(newar),source=bind(source),upstream=bind(upstream),policy=bind(HERE/'gpu_vm_alignment.h'),originalObjectReproducedByteIdentically=True,changedMembers=[obj.name],replacement=bind(obj),commands=commands,unchangedMembers=unchanged,physicalMemoryAndArenaCapacityUnchanged=True,explicitResourceAlignmentPreserved=True,driver202ControllerFixUnchanged=True,physicalPs4Verified=False),indent=2)+'\n',encoding='utf-8');print(target)
