"""Compatibility metadata revision; never mutates completed target outputs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();data=p.read_bytes();return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def main():
 target=ROOT/'artifacts/hotspot-zero-fast-bits-full-v3.json';assert not target.exists()
 previous=ROOT/'artifacts/hotspot-zero-fast-bits-v2.json';new=json.loads(previous.read_text());base=json.loads(Path(new['ancestorBuild']['path']).read_text());result=dict(base);result.update(new)
 changed={u['member']:u for u in new['units']};units=[]
 for original in base['units']:
  unit=dict(original)
  if unit['member'] in changed:
   latest=changed[unit['member']];unit.update(source=latest['source'],object=latest['object'],oldObject=original['object']['path'],oldObjectSha256=original['object']['sha256'])
   command=next(c for c in new['commands'] if '-o' in c['command'] and c['command'][c['command'].index('-o')+1]==latest['object']['path'])
   unit.update(command=command['command'],exitCode=command['exitCode'],log=command['log'])
   unit['dependencies']=[new['header'] if Path(d['path']).name=='zeroInterpreter_zero.hpp' else d for d in original.get('dependencies',[])]
  units.append(unit)
 assert len(units)==510;result['units']=units;result['compactBuild']=bind(previous)
 result['onlyVmSourceChange']='Four pure Float/Double raw-bit Zero method entries plus a bootstrap-only reversible C control; guarded O3 interpreter, image gate and 507 other VM members unchanged.'
 result['scope']=new['scope'];result['previousFeatureBuild']=new['ancestorBuild'];result['nativePlay']=False
 out=Path('D:/PS4-Java-Builds/zero-fast-bits-getters-reference-v3')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ);env.pop('_JAVA_OPTIONS',None);jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=120);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,p;return r.stdout
 classes=out/'classes';classes.mkdir();probe=new['probeJar']['path'];run([jdk/'javac.exe','-cp',probe,'-d',classes,HERE/'FloatBitsGetterReference.java'],'compile-exact-probe-getter-api');text=run([jdk/'java.exe','-Xint','-cp',str(classes)+os.pathsep+probe,'org.ps4java.launch.FloatBitsGetterReference'],'execute-exact-probe-getter-api');ref=json.loads(re.search(r'FLOAT_BITS_GETTERS_REFERENCE (\{.*\})',text)[1]);assert ref['checks']==11
 result['getterReference']=dict(checks=11,source=bind(HERE/'FloatBitsGetterReference.java'),commands=commands,targetFastLeafExercised=False)
 result['fullMetadataTest']=bind(__file__);target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),getterChecks=11,units=len(units))),flush=True)
if __name__=='__main__':main()
