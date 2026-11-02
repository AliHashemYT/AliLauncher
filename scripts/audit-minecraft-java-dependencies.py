"""Inventory pinned1.20.1 third-party Java dependencies without downloading the game.

jdeps gives conservative static references, including optional code. Its module
union is not a claim that every referenced module is needed at game startup.
"""
import argparse,hashlib,json,os,re,subprocess,urllib.parse,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MANIFEST_SHA1='c0a00f47b3dae01d83e21be9a646c9232379d9ab'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def checked_artifact(artifact,cache,offline=False):
 name=artifact['path'];parts=name.split('/')
 if '\\' in name or name.startswith('/') or any(p in ('','.','..') for p in parts):raise ValueError('Unsafe Maven artifact path')
 size=artifact['size'];sha=artifact['sha1'];url=urllib.parse.urlsplit(artifact['url'])
 if type(size) is not int or not 0<size<=64*1024*1024 or not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError('Artifact bounds/hash')
 if url.scheme!='https' or url.netloc!='libraries.minecraft.net' or url.path!='/'+name or url.query or url.fragment:raise ValueError('Unapproved artifact URL')
 p=cache/sha/name.rsplit('/',1)[-1]
 if p.exists():
  with p.open('rb') as f:actual=hashlib.file_digest(f,'sha1').hexdigest()
  if p.stat().st_size!=size or actual!=sha:raise ValueError('Corrupted cached artifact; preserved for inspection: '+str(p))
 elif offline:raise ValueError('Missing offline artifact: '+name)
 else:
  p.parent.mkdir(parents=True,exist_ok=True);temporary=p.with_suffix('.download')
  if temporary.exists():raise ValueError('Incomplete previous download preserved: '+str(temporary))
  h=hashlib.sha1();count=0
  with urllib.request.urlopen(artifact['url'],timeout=30) as response,temporary.open('xb') as f:
   while block:=response.read(1024*1024):
    count+=len(block)
    if count>size:raise ValueError('Artifact exceeds official size')
    h.update(block);f.write(block)
  if count!=size or h.hexdigest()!=sha:raise ValueError('Artifact hash/size mismatch; retained '+str(temporary))
  temporary.rename(p)
 return p
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--offline',action='store_true');args=ap.parse_args()
 inventory=ROOT/'artifacts/minecraft-native-inventory-1.20.1.json';prior=json.loads(inventory.read_text());manifest=Path(prior['source']['path']);data=manifest.read_bytes()
 assert hashlib.sha1(data).hexdigest()==MANIFEST_SHA1 and binding(manifest)['sha256']==prior['source']['sha256']
 version=json.loads(data);assert version['id']=='1.20.1' and version['javaVersion']['majorVersion']==17
 out=Path('D:/PS4-Java-Builds/minecraft-java-dependencies')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 cache=Path('D:/PS4-Java-Builds/minecraft-library-audit-cache');libraries=[];excluded=[];paths=[]
 for item in version['libraries']:
  name=item['name'];coordinate=name.split(':');artifact=item.get('downloads',{}).get('artifact')
  if len(coordinate)>3 or not artifact or not artifact['path'].endswith('.jar'):
   excluded.append(dict(name=name,reason='Classifier or non-Java artifact; no Orbis native selection implied'));continue
  p=checked_artifact(artifact,cache,args.offline);paths.append(p);libraries.append(dict(name=name,official=artifact,file=binding(p),rules=item.get('rules',[])))
 tools=ROOT/'.deps/jdk-17.0.16+8/bin';jdeps=tools/'jdeps.exe';command=[str(jdeps),'--multi-release','17','--ignore-missing-deps','--print-module-deps','--class-path',os.pathsep.join(map(str,paths)),*map(str,paths)]
 result=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=180);log=out/'jdeps.log';log.write_text(result.stdout+result.stderr);assert result.returncode==0,str(log)
 lines=[s.strip() for s in result.stdout.splitlines() if s.strip()];assert lines and re.fullmatch(r'[a-z0-9_.]+(?:,[a-z0-9_.]+)*',lines[-1]),str(log)
 modules=lines[-1].split(',');available={'java.base','jdk.unsupported'}
 report=dict(schema=1,status='pinned_third_party_java_static_dependency_inventory',recordedAtUtc=datetime.now(timezone.utc).isoformat(),manifest=binding(manifest),manifestSha1=MANIFEST_SHA1,libraries=libraries,excluded=excluded,tool=binding(jdeps),command=command,exitCode=result.returncode,log=binding(log),staticModuleUnion=modules,probeImageModules=sorted(available),staticReferencesOutsideProbeImage=sorted(set(modules)-available),missingDependencyReferencesIgnored=True,gameJarDownloaded=False,actualMinecraftClassesAnalyzed=False,consoleTested=False,nativePlay=False,inputs=[binding(__file__),binding(inventory)],scope='Host JDK17 jdeps on hash-verified official third-party Java artifacts only. Conservative static module references include optional/platform code and cannot establish the active Minecraft module set. Desktop classifier binaries and game JAR excluded. Actual target execution and module/native ports remain required.')
 target=ROOT/'artifacts/minecraft-java-dependency-audit-1.20.1.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],libraries=len(libraries),staticModuleUnion=modules,report=str(target))))
if __name__=='__main__':main()
