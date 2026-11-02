"""Prepare the exact upstream stable1.20.1 pack through the real installer."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,shutil,zipfile,hashlib
target=ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json';assert not target.exists()
selected=Path('G:/OrbisCraft-Builds/fo-catalog-2.12');version=json.loads((selected/'selected.json').read_text());assert version['id']=='LpdvzsNf' and version['version_number']=='5.2.8'
f=next(x for x in version['files']if x['primary']);archive=selected/f['filename'];assert bind(archive)['bytes']==f['size'] and hashlib.sha512(archive.read_bytes()).hexdigest()==f['hashes']['sha512']
out=Path('G:/OrbisCraft-Builds/fabulously-optimized-seed-2.12')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label,timeout=300):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=timeout);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True)
prior=json.loads((ROOT/'artifacts/native-launcher-build-1.95-v1.json').read_text());cp=Path(prior['outputDirectory'])/'classes'
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'services/LauncherServicesWorker.java',HERE/'services/FoPrepareReference.java'],'compile-real-pack-installer-reference')
trust=json.loads((ROOT/'artifacts/launcher-trust-1.87-v1.json').read_text())['store']['path']
run([jdk/'java.exe','-Dps4java.trustStore='+trust,'-cp',str(out/'classes')+os.pathsep+str(cp),'org.ps4java.services.FoPrepareReference',out/'state',archive],'official-FO52-files-real-HTTPS-hash-path-transaction',600)
game=out/'state/instances/i-fo-528/game';seed=out/'package/runtime/fabric/fabulously-optimized-5.2.8';seed.mkdir(parents=True)
for p in game.iterdir():
 if p.name in ['saves','screenshots','logs']:continue
 if p.is_dir():shutil.copytree(p,seed/p.name)
 elif p.is_file():shutil.copyfile(p,seed/p.name)
result=json.loads((out/'state/result.json').read_text());assert result['files']==52
audits=[]
for p in sorted((seed/'mods').iterdir()):
 with zipfile.ZipFile(p)as z:
  m=json.loads(z.read('fabric.mod.json'));audits.append(dict(file=p.name,modId=m['id'],version=m['version'],disabled=p.name.endswith('.disabled'),sha256=bind(p)['sha256']))
adapt=dict(schema=1,upstreamProject='1KVo5zza',upstreamVersion='LpdvzsNf',pack='Fabulously Optimized',packVersion='5.2.8',minecraft='1.20.1',upstreamFabricLoader='0.14.22',orbisFabricLoader='0.16.14',reason='Use the existing Orbis-adapted loader; upstream mod/resource bytes unchanged. This is an experimental PS4 adaptation, not an upstream-supported platform.',physicalPs4Verified=False,disabledNativePayloads=result['warnings'])
(seed/'orbis-pack.json').write_text(json.dumps(adapt,indent=2)+'\n')
files=[dict(packagePath='runtime/fabric/fabulously-optimized-5.2.8/'+p.relative_to(seed).as_posix(),**bind(p))for p in sorted(seed.rglob('*'))if p.is_file()]
target.write_text(json.dumps(dict(schema=1,status='official_stable_FO_real_installer_PC_prepared_not_PS4_verified',outputDirectory=str(out),packageRoot=str(out/'package'),upstreamVersion=version,archive=bind(archive),files=files,mods=audits,adaptation=adapt,source=bind(HERE/'services/FoPrepareReference.java'),installerBuild=bind(ROOT/'artifacts/native-launcher-build-1.95-v1.json'),commands=commands,worldsCopied=False,proprietaryGameFilesIncluded=False),indent=2)+'\n');print(target)
