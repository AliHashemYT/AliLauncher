"""Derive a loader with two bounded raw-byte hooks; preserve upstream mod JARs."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,zipfile,subprocess,os,shutil,hashlib

target=ROOT/'artifacts/launcher-mod-compat-2.02-v1.json';assert not target.exists()
seedPath=ROOT/'artifacts/fabric-resource-pool-1.94-v1.json';seed=json.loads(seedPath.read_text())
out=Path('H:/PS4-Java-Builds/launcher-mod-compat-2.02')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
original=Path(seed['packageRoot'])/'runtime/fabric/fabric-loader-0.16.14-orbis.2.jar'
with zipfile.ZipFile(original) as z:expected=hashlib.sha256(z.read('net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class')).hexdigest()
base=json.loads((ROOT/'artifacts/native-launcher-build-1.85-v4.json').read_text())
libs=list((Path(seed['packageRoot'])/'runtime/fabric').glob('*.jar'))
cp=os.pathsep.join(map(str,libs));jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[]
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',env=env,timeout=120)
 log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'fabric/PatchModCompatibilityLoader.java'],'compile-loader-patch')
newRoot=out/'package';shutil.copytree(Path(seed['packageRoot']),newRoot)
old=newRoot/'runtime/fabric'/original.name;old.unlink();new=old.with_name('fabric-loader-0.16.14-orbis.3.jar')
run([jdk/'java.exe','-Xverify:all','-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.fabric.PatchModCompatibilityLoader',original,new,expected],'apply-loader-patch')
with zipfile.ZipFile(original)as a,zipfile.ZipFile(new)as b:
 assert a.namelist()==b.namelist();changed=[n for n in a.namelist()if a.read(n)!=b.read(n)]
 assert changed==['net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class']
payloads=dict(seed['payloads']);files=[];replaced=0
for row in seed['files']:
 if row['packagePath']=='runtime/fabric/'+original.name:
  row=dict(row);row.update(bind(new));row['packagePath']='runtime/fabric/'+new.name;replaced+=1
 files.append(row)
assert replaced==1
receipt=dict(seed);receipt.update(schema=1,outputDirectory=str(out),packageRoot=str(newRoot),payloads=payloads,files=files,baseline=bind(seedPath),upstreamLoader=bind(original),derivedLoader=bind(new),changedEntries=changed,rawHookSites=2,commands=commands,source=bind(HERE/'fabric/PatchModCompatibilityLoader.java'),physicalPs4Verified=False,modJarsChanged=False)
target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print(target)
