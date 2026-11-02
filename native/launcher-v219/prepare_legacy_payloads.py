"""Bind only community runtime/platform assets, never Minecraft client/assets or credentials."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess,os,zipfile,sys
from common import ROOT,HERE,bind
target=ROOT/'artifacts/launcher-legacy-payloads-2.19-v2.json';assert not target.exists()
forgeReceipt=Path(sys.argv[1]);forge=json.loads(forgeReceipt.read_text());adaptation=json.loads(Path(forge['build']['path']).read_text())
platformPath=ROOT/'native/legacy-lwjgl2/java-build-v4.json';p=json.loads(platformPath.read_text());suppPath=ROOT/'native/legacy-lwjgl2/supplement-build-v2.json';s=json.loads(suppPath.read_text());typedPath=ROOT/'native/legacy-runtime-v219/interfaces-build.json';t=json.loads(typedPath.read_text())
out=Path('G:/OrbisCraft-Builds/launcher-legacy-payloads-2.19')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
payloads={
 'runtime/legacy189/platform-backend.jar':p['parentBackend'],'runtime/legacy189/platform-facade.jar':p['childFacade'],
 'runtime/legacy189/supplement-backend.jar':s['parentBackend'],'runtime/legacy189/supplement-facade.jar':s['childFacade'],
 'runtime/legacy189/gl-backend.jar':t['parentBackend'],'runtime/legacy189/gl-facade.jar':t['childFacade'],
 'runtime/legacy189/forge17-adaptation.jar':adaptation['adaptation'],
 'launcher/forge189-lock.json':bind(ROOT/'native/forge189/forge189-lock-v3.json')}
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';content=Path(forge['contentRoot']);launch=next(content.rglob('launchwrapper-1.12.jar'));modern=Path(json.loads((ROOT/'artifacts/native-launcher-package-2.15-v1.json').read_text())['outputDirectory'])/'extracted/uroot/runtime/fabric'
cp=os.pathsep.join(map(str,[launch,*modern.glob('asm-*.jar')]));classes=out/'tweaker-classes';compileSources=[ROOT/'native/legacy-runtime'/n for n in ['LegacyClassMapping.java','NativeTweaker.java','NativeTransformer.java']]
command=list(map(str,[jdk/'javac.exe','--release','8','-cp',cp,'-d',classes,*compileSources]));r=subprocess.run(command,capture_output=True,text=True,timeout=120);log=out/'compile-native-image-tweaker.log';log.write_text(r.stdout+r.stderr);assert not r.returncode,str(log)
jar=out/'forge-native-tweaker.jar'
with zipfile.ZipFile(jar,'w',compression=zipfile.ZIP_DEFLATED)as z:
 for f in(classes/'org/ps4java/legacyforge').glob('*.class'):z.write(f,f.relative_to(classes).as_posix())
 assert all(n.startswith('org/ps4java/legacyforge/')for n in z.namelist())
payloads['runtime/legacy189/forge-native-tweaker.jar']=bind(jar)
manifest=out/'legacy189-ready.ini';manifest.write_bytes(b'schema=1\nversion=1.8.9\nstatus=experimental\nnativeApi=true\nforge=true\n');payloads['launcher/legacy189-ready.ini']=bind(manifest)
for row in payloads.values():assert bind(row['path'])==row
target.write_text(json.dumps(dict(schema=1,status='experimental_legacy_platform_implementation_not_physical_PS4_verification',platform=bind(platformPath),supplement=bind(suppPath),typed=bind(typedPath),forge=bind(forgeReceipt),payloads=payloads,commands=[dict(command=command,exitCode=r.returncode,log=bind(log))],sources=[bind(p)for p in compileSources]+[bind(__file__)],proprietaryMinecraftContentIncluded=False,optifineIncluded=False,physicalPS4Verified=False),indent=2)+'\n');print(target)
