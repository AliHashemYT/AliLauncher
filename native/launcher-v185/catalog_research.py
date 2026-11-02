"""Pin public candidate metadata; nothing is activated or labelled PS4 verified."""
from pathlib import Path
from datetime import datetime,timezone
import json,urllib.request,urllib.parse,hashlib
from common import ROOT,HERE,bind
target=ROOT/'artifacts/native-launcher-candidates-1.85-v1.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/native-launcher-candidates-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
def get(url,label):
 req=urllib.request.Request(url,headers={'User-Agent':'OrbisCraft/0.1 (native PS4 compatibility research)','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=30)as response:data=response.read(4*1024*1024+1)
 assert len(data)<=4*1024*1024;p=out/(label+'.json');p.write_bytes(data);return json.loads(data),bind(p)
loader,receipt=get('https://meta.fabricmc.net/v2/versions/loader/1.20.1/0.16.14/profile/json','fabric-loader-0.16.14')
assert loader['mainClass']=='net.fabricmc.loader.impl.launch.knot.KnotClient'
mods=[];errors=[]
for slug in ['fabric-api','controlify','lithium','ferrite-core','sodium','immediatelyfast','modernfix','entityculling']:
 try:
  query=urllib.parse.urlencode({'game_versions':'["1.20.1"]','loaders':'["fabric"]'})
  versions,source=get('https://api.modrinth.com/v2/project/'+slug+'/version?'+query,slug)
  chosen=next((x for x in versions if x['version_type']=='release'),versions[0]if versions else None)
  if chosen:mods.append(dict(project=slug,version=chosen['version_number'],versionId=chosen['id'],dependencies=chosen['dependencies'],files=[{k:f[k]for k in ['filename','hashes','url','size','primary']}for f in chosen['files']],metadata=source,ps4Compatibility='Experimental',physicallyVerified=False,enabledByDefault=False,nativeDependencyAuditRequired=slug in ['controlify','sodium','immediatelyfast','modernfix']))
 except Exception as e:errors.append(dict(project=slug,error=type(e).__name__+': '+str(e)))
target.write_text(json.dumps(dict(schema=1,minecraft='1.20.1',loaderVersion='0.16.14',loaderProfile=receipt,loaderMainClass=loader['mainClass'],candidates=mods,errors=errors,modsInstalled=False,ps4FabricBootVerified=False,allDefaultsDisabledUntilHardwareValidation=True,source=bind(__file__)),indent=2)+'\n')
print('Pinned candidate metadata:',len(mods),'errors:',len(errors))
