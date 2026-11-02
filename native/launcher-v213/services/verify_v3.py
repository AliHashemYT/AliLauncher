"""Compile the exact native service worker and exercise it, without touching console data."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,subprocess,hashlib,zipfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(path):
 p=Path(path).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
 target=ROOT/'artifacts/native-launcher-services-reference-1.86-v3.json'
 assert not target.exists()
 out=Path('H:/PS4-Java-Builds/launcher-services-1.86')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 steps=[]
 def run(args,label,timeout=240,allow=False):
  args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
  p=out/(label+'.log');p.write_text(r.stdout+r.stderr);steps.append(dict(command=args,exitCode=r.returncode,log=bind(p)))
  if not allow:assert r.returncode==0,str(p)
  return r
 sources=[HERE/'Json.java',HERE/'LauncherServicesWorker.java'];host=out/'host-classes';native=out/'native-classes'
 run([JDK/'javac.exe','-d',host,*sources,HERE/'ServicesReference.java'],'compile-host-reference')
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','-XDstringConcat=inline','-d',native,*sources],'compile-actual-sparse-runtime')
 jar=out/'orbiscraft-services.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',native,'.'],'jar-native-worker')
 reference=out/'fixture-root';run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',host,'org.ps4java.services.ServicesReference',reference],'services-fixtures')
 live=out/'live-root';(live/'jobs').mkdir(parents=True);(live/'instances/i-network-fixture/game/mods').mkdir(parents=True)
 (live/'instances/i-network-fixture/instance.ini').write_text('schema=2\nid=i-network-fixture\nname=Network Fixture\nminecraft=1.20.1\nloader=fabric\nfabricLoader=0.16.14\nheapMiB=2048\nlastPlayed=0\ntemplate=custom\ngameMode=auto\ncompatibility=experimental\n')
 jobs=[]
 def job(label,request):
  d=live/'jobs'/label;d.mkdir();q=d/'request.json';p=d/'result.json';q.write_text(json.dumps(dict(schema=1,**request)))
  run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',native,'org.ps4java.services.LauncherServicesWorker',live,q,p],label,timeout=300)
  v=json.loads(p.read_text());assert v['ok'],v
  jobs.append(dict(action=request['action'],request=bind(q),response=bind(p),display=bind(d/'display.ini')));return v['result']
 catalog=job('official-complete-catalog',dict(action='catalog',limit=2048,requireRefresh=True));assert catalog['catalogTotal']>700 and catalog['total']==catalog['catalogTotal'];assert any(x['id']=='1.20.1'for x in catalog['versions'])
 historical=job('official-historical-search',dict(action='catalog',query='b1.7',type='old_beta'));assert historical['versions']and all(not x['canLaunch']for x in historical['versions'])
 snapshot=job('official-snapshot-filter',dict(action='catalog',type='snapshot',limit=10));assert snapshot['versions']and all(x['type']=='snapshot'for x in snapshot['versions'])
 metadata=job('official-1.20.1-metadata',dict(action='catalog.metadata',version='1.20.1'));assert metadata['metadata']['id']=='1.20.1'
 search=job('live-modrinth-filtered-search',dict(action='modrinth.search',query='FerriteCore',version='1.20.1',type='mod'));assert search['hits']
 versions=job('live-modrinth-compatible-versions',dict(action='modrinth.versions',projectId='ferrite-core',version='1.20.1'));chosen=next((x for x in versions if x['version_type']=='release'),versions[0]);assert '1.20.1'in chosen['game_versions']and'fabric'in chosen['loaders']
 installed=job('live-modrinth-verified-install',dict(action='mods.install',instanceId='i-network-fixture',versionId=chosen['id']));assert installed['changed']>=1
 files=[]
 for project,v in installed['installed'].items():
  p=live/'instances/i-network-fixture/game/mods'/(v['filename']+(''if v['enabled']else'.disabled'));assert p.is_file();assert hashlib.sha512(p.read_bytes()).hexdigest()==v['sha512'];files.append(dict(project=project,versionId=v['versionId'],version=v['version'],file=bind(p),enabled=v['enabled'],ps4Compatibility=v['ps4Compatibility']))
 result=dict(schema=1,status='pc_reference_passed',consoleTested=False,nativeServiceWorker=bind(jar),sources=[bind(p)for p in sources],referenceSource=bind(HERE/'ServicesReference.java'),commands=steps,fixtureResult=bind(reference/'reference-result.json'),liveJobs=jobs,officialCatalogCount=catalog['catalogTotal'],liveInstalledMods=files,physicalPS4ModLoadVerified=False,existingConsoleDataTouched=False,entitlementsBypassed=False,tlsValidationDisabled=False,outputDirectory=str(out),limitations=['PC tests do not establish Orbis HTTPS/network behavior or physical UI input.','Other catalog game versions remain not yet supported.','Modrinth repository compatibility is not PS4 verification.','Packs require the pinned Fabric installation before launch.'])
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)

if __name__=='__main__':main()


