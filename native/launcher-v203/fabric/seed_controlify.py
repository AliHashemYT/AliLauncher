"""Authentic upstream Controlify experiment; existing instances are never modified."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,urllib.request,zipfile,shutil
ROOT=Path(__file__).resolve().parents[3]
out=Path('H:/PS4-Java-Builds/fabric-seed-1.87')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
old=json.loads((ROOT/'artifacts/native-fabric-seed-1.86-v2.json').read_text());source=Path(old['packageRoot'])/'runtime/fabric';tree=out/'package/runtime/fabric'
shutil.copytree(source,tree,ignore=shutil.ignore_patterns('default-mods','minecraft-*.jar','ready.ini'))
mods=tree/'default-mods';mods.mkdir();records={};versions=[]
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'OrbisCraft-private-development/1.87'}),timeout=45)as f:
  assert f.url.startswith('https://');data=f.read(32*1024*1024+1)
 assert len(data)<=32*1024*1024;return data
def bind(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
# A narrow first hardware combination. The renderer-changing candidates are not silently activated.
for slug in ['fabric-api','controlify','yacl','lithium','ferrite-core']:
 project=json.loads(fetch('https://api.modrinth.com/v2/project/'+slug));(out/(slug+'-project.json')).write_text(json.dumps(project,indent=2))
 candidates=json.loads(fetch('https://api.modrinth.com/v2/project/'+project['id']+'/version?loaders=%5B%22fabric%22%5D&game_versions=%5B%221.20.1%22%5D'))
 pin=next(v for v in json.loads((Path(__file__).parent/'mods.lock.json').read_text())['mods']if v['project']==slug)
 chosen=next(v for v in candidates if v['id']==pin['versionId'])
 file=next(f for f in chosen['files']if f['primary']);data=fetch(file['url']);assert len(data)==file['size']
 for algorithm,value in file['hashes'].items():assert hashlib.new(algorithm,data).hexdigest()==value
 target=mods/file['filename'];target.write_bytes(data)
 with zipfile.ZipFile(target)as z:
  meta=json.loads(z.read('fabric.mod.json'));natives=[n for n in z.namelist()if n.lower().endswith(('.dll','.so','.dylib','.prx','.sprx'))]
 assert project['license']['id']!='LicenseRef-All-Rights-Reserved'
 records[project['id']]=dict(versionId=chosen['id'],name=project['title'],version=meta['version'],filename=file['filename'],dependencies=chosen['dependencies'],sha512=file['hashes']['sha512'],sha1=file['hashes']['sha1'],enabled=True,ps4Compatibility='Experimental',physicalPs4Verified=False)
 versions.append(dict(project=slug,modId=meta['id'],version=meta['version'],license=project['license'],dependencies=chosen['dependencies'],metadata=meta,desktopNativeEntries=natives,upstreamFile=file,local=bind(target)))
 print(slug,meta['version'],flush=True)
(mods/'.orbiscraft-installed.json').write_text(json.dumps(records,indent=2)+'\n')
config=tree/'default-config';config.mkdir();(config/'controlify.json').write_text(json.dumps(dict(controllers={},global_={}),indent=2))
(config/'controlify.json').write_text(json.dumps({'controllers':{},'global':{'load_vibration_natives':False,'vibration_onboarded':True,'use_enhanced_steam_deck_driver':False}},indent=2)+'\n')
# Signed official content is prepared locally on console after an authorized download; never in this PKG.
ready=dict(schema='2',minecraft='1.20.1',loader='fabric',fabricLoader='0.16.14',compatibility='Experimental',physicalPs4Verified='false',client='/data/ps4java/launcher/v1/shared/1.20.1/minecraft-1.20.1-orbis-official.jar',modCount=str(len(records)),jniParentPrefixes='org.lwjgl.,org.ps4java.launch.',defaultModDirectory='/app0/runtime/fabric/default-mods')
(tree/'ready.ini').write_text(''.join(k+'='+v+'\n'for k,v in ready.items()))
files=[dict(packagePath='runtime/fabric/'+p.relative_to(tree).as_posix(),**bind(p))for p in sorted(tree.rglob('*'))if p.is_file()]
report=dict(schema=1,packageRoot=str(out/'package'),files=files,mods=versions,customControllerModIncluded=False,proprietaryGameFilesIncluded=False,consoleTested=False,existingInstancesModified=False,defaultControllerBackend='upstream GLFW fallback; SDL3 download declined in new-instance config; physical verification required',remainingCandidates=['sodium','immediatelyfast','modernfix','entityculling'])
(ROOT/'artifacts/native-fabric-seed-1.87-v3.json').write_text(json.dumps(report,indent=2)+'\n');print(out)
