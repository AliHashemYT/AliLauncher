"""Change only the compiled runtime image-size contract, not C1/GC/heap behavior."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,re,subprocess,shutil,os,hashlib
def main():
 target=ROOT/'artifacts/runtime-image-contract-2.24-v1.json';assert not target.exists()
 baselinePath=ROOT/'artifacts/minecraft-c1-build-1.72-v2.json';base=json.loads(baselinePath.read_text())
 delivered=json.loads((ROOT/'artifacts/native-launcher-build-1.89-v4.json').read_text());assert base['activeJvmArchive']==delivered['activeJvmArchive']
 image=json.loads((ROOT/'artifacts/launcher-modules-1.89-v3.json').read_text())['runtimeImage'];assert bind(image['path'])==image
 old=base['primitivesSource'];assert bind(old['path'])==old
 text=Path(old['path']).read_text();needle='const uint64_t pinned_image_bytes = 35736145ULL;';assert text.count(needle)==1
 out=Path('G:/OrbisCraft-Builds/runtime-image-contract-2.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 source=out/'zero-hotspot-primitives.cpp';source.write_text(text.replace(needle,'const uint64_t pinned_image_bytes = '+str(image['bytes'])+'ULL;'))
 assert source.read_text().replace(str(image['bytes'])+'ULL','35736145ULL')==text
 commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,timeout=180):
  c=list(map(str,c));r=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=timeout);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True);return r.stdout
 original=next(row['command'] for row in base['commands']if '-c'in row['command']and row['command'][row['command'].index('-c')+1]==old['path'])
 c=list(original);c[c.index('-c')+1]=str(source);obj=out/'zero-hotspot-primitives.o';c[c.index('-o')+1]=str(obj);run(c,'compile-exact-primitives-with-new-image-contract')
 archive=out/'libhotspot-orbis-c1-image190.a';assert bind(base['activeJvmArchive']['path'])==base['activeJvmArchive'];shutil.copyfile(base['activeJvmArchive']['path'],archive)
 run([LLVM/'llvm-ar.exe','r',archive,obj],'replace-only-image-contract-member')
 before=run([LLVM/'llvm-ar.exe','t',base['activeJvmArchive']['path']],'baseline-members').splitlines();after=run([LLVM/'llvm-ar.exe','t',archive],'candidate-members').splitlines();assert before==after and len(set(before))==len(before)
 # Compare every other archive member, using llvm-ar's actual extracted bytes.
 for label,path in [('old',base['activeJvmArchive']['path']),('new',archive)]:
  folder=out/label;folder.mkdir();command=[str(LLVM/'llvm-ar.exe'),'x',str(path)];r=subprocess.run(command,cwd=folder,capture_output=True,text=True);assert not r.returncode
 changed=[];retained=[]
 for member in before:
  a=hashlib.sha256((out/'old'/member).read_bytes()).hexdigest();b=hashlib.sha256((out/'new'/member).read_bytes()).hexdigest()
  if a!=b:changed.append(member)
  else:retained.append(dict(member=member,sha256=b))
 assert changed==['zero-hotspot-primitives.o'],changed
 result=dict(schema=1,status='one_member_image_contract_repair_not_physical_VM_pass',baseline=bind(baselinePath),oldArchive=base['activeJvmArchive'],oldSource=old,source=bind(source),object=bind(obj),archive=bind(archive),image=image,oldImageBytes=35736145,newImageBytes=image['bytes'],changedMembers=changed,retainedMembers=retained,commands=commands,c1AlgorithmsChanged=False,gcOrHeapPolicyChanged=False,physicalPs4Verified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
