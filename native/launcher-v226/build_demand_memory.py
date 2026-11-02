"""Reproduce delivered 213 RADV object; replace only its demand-memory adapter."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,shlex,subprocess,os,shutil,hashlib
target=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';assert not target.exists()
baselinePath=ROOT/'artifacts/launcher-gpu-demand-2.13-v1.json';baseline=json.loads(baselinePath.read_text());oldar=Path(baseline['archive']['path']);assert bind(oldar)==baseline['archive']
tree=Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target');row=next(x for x in json.loads((tree/'compile_commands.json').read_text())if x['file'].endswith('/ac_orbis_drm.c'))
out=Path('G:/OrbisCraft-Builds/gpu-demand-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
def compile(source,include,obj,label):
 c=shlex.split(row['command']);c[c.index('-o')+1]=str(obj);c[c.index('-c')+1]=str(source);c=[x for x in c if x!='-MD']
 for flag in ['-MF','-MQ']:i=c.index(flag);del c[i:i+2]
 c[1:1]=['-I',str(include),'-Wno-builtin-macro-redefined','-D__DATE__="Oct 24 2026"','-D__TIME__="00:00:00"']
 p=subprocess.run(c,cwd=tree,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
original=ROOT/'native/launcher-v213';obj=out/'reproduced-ac_orbis_drm.c.o';compile(original/'ac_orbis_drm.c',original,obj,'reproduce-delivered-213-demand-object');assert obj.read_bytes()==subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,'ac_orbis_drm.c.o'])
new=out/'ac_orbis_drm.c.o';compile(HERE/'ac_orbis_drm.c',HERE,new,'compile-demand-backed-GPU-memory');archive=out/oldar.name;shutil.copyfile(oldar,archive);archive.chmod(0o666);subprocess.run([LLVM/'llvm-ar.exe','r',archive,new],check=True)
members=subprocess.check_output([LLVM/'llvm-ar.exe','t',oldar],text=True).splitlines();assert members==subprocess.check_output([LLVM/'llvm-ar.exe','t',archive],text=True).splitlines();kept=[m for m in members if m!='ac_orbis_drm.c.o'];unchanged=[]
for i in range(0,len(kept),64):
 group=kept[i:i+64];a=subprocess.check_output([LLVM/'llvm-ar.exe','p',oldar,*group]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',archive,*group]);assert a==b;unchanged.append(dict(members=group,sha256=hashlib.sha256(a).hexdigest()))
target.write_text(json.dumps(dict(schema=1,baseline=bind(baselinePath),baselineArchive=bind(oldar),archive=bind(archive),originalObjectReproducedByteIdentically=True,changedMembers=['ac_orbis_drm.c.o'],unchangedMembers=unchanged,source=bind(HERE/'ac_orbis_drm.c'),placementPolicy=bind(HERE/'gpu_va_policy.h'),demandPolicy=bind(HERE/'gpu_demand_memory.h'),commands=commands,outputDirectory=str(out),reservedVirtualWindowBytes=2147483648,initialPhysicalPrivateBytes=33570816,wholeVirtualWindowPhysicallyBacked=False,physicalPs4Verified=False),indent=2)+'\n');print(target)
