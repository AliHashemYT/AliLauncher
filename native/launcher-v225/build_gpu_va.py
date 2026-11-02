"""Replace only the consumed ac_orbis_drm object; preserve all other RADV/WSI members."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,os,shutil,hashlib

target=ROOT/'artifacts/launcher-gpu-va-2.02-v1.json';assert not target.exists()
old=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
basePath=ROOT/'artifacts/wsi-native-1.76-v2.json';base=json.loads(basePath.read_text());oldar=Path(base['archive']['path']);assert bind(oldar)==base['archive']
out=Path('H:/PS4-Java-Builds/launcher-gpu-va-2.02')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
row=next(x for x in json.loads((old/'compile_commands.json').read_text(encoding='utf-8'))if x['file'].endswith('/ac_orbis_drm.c'))
def compile(source,output,label):
 c=shlex.split(row['command']);c[c.index('-o')+1]=str(output)
 if source:c[c.index('-c')+1]=str(source)
 c=[x for x in c if x!='-MD']
 for flag in ['-MF','-MQ']:i=c.index(flag);del c[i:i+2]
 c[1:1]=['-I',str(HERE)]
 # The sole nondeterministic bytes in the original object are these diagnostic strings.
 # Reproduce its original compile stamp for the baseline, then use a fixed candidate stamp.
 c[1:1]=['-Wno-builtin-macro-redefined','-D__DATE__="Oct 13 2026"' if not source else '-D__DATE__="Oct 24 2026"','-D__TIME__="08:23:55"' if not source else '-D__TIME__="00:00:00"']
 r=subprocess.run(c,cwd=old,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
 log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
 return output
originalSource=(old/row['file']).resolve()
baselineObject=compile(None,out/'baseline-ac_orbis_drm.c.o','reproduce-baseline')
originalBytes=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,'ac_orbis_drm.c.o'])
assert baselineObject.read_bytes()==originalBytes,'Consumed driver object does not reproduce from the presumed source; stop'
obj=compile(HERE/'ac_orbis_drm.c',out/'ac_orbis_drm.c.o','compile-VA-policy')
newar=out/oldar.name;shutil.copyfile(oldar,newar);newar.chmod(0o666)
subprocess.run([LLVM/'llvm-ar.exe','r',newar,obj],check=True)
members=subprocess.check_output([LLVM/'llvm-ar.exe','t',oldar],text=True).splitlines()
assert members==subprocess.check_output([LLVM/'llvm-ar.exe','t',newar],text=True).splitlines()
unchanged=[];retained=[m for m in members if m!='ac_orbis_drm.c.o']
for i in range(0,len(retained),64):
 batch=retained[i:i+64];a=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,*batch]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',newar,*batch]);assert a==b;unchanged.append(dict(members=batch,sha256=hashlib.sha256(a).hexdigest()))
result=dict(schema=1,outputDirectory=str(out),baseline=bind(basePath),baselineArchive=bind(oldar),archive=bind(newar),upstreamSource=bind(originalSource),source=bind(HERE/'ac_orbis_drm.c'),policy=bind(HERE/'gpu_va_policy.h'),baselineObjectReproducedByteIdentically=True,replacement=bind(obj),changedMembers=['ac_orbis_drm.c.o'],unchangedMembers=unchanged,commands=commands,arenaCapacityUnchanged=True,physicalMemoryTypesUnchanged=True,onePageGuardPreserved=True,reuseRequiresGpuCompletion=True,pressureWaitMaximumNs=50000000,physicalPs4Verified=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(target)
