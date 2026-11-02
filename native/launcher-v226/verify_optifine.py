"""Bind real upstream M5, official download and actual game reference outcomes; no PS4 pass inferred."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile,hashlib,subprocess,os,datetime
bp=ROOT/'artifacts/native-launcher-build-2.26-v4.json';b=json.loads(bp.read_text());classes=Path(b['outputDirectory'])/'classes'
hostPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144705873259Z/receipt.json');h=json.loads(hostPath.read_text());assert bind(h['log']['path'])==h['log'];log=Path(h['log']['path']).read_text(errors='replace')
assert h['settingsMenusTested'] and h['geometryPatch'] and h['toolkitUnavailableFixture'] and h['mode']=='optifine' and h['actualMenuStableAndNormalQuit'] and h['exitCode']==0 and not h['timedOut']
assert log.count('WORLD_FIXTURE SAVE_QUIT_RETURNED entries=')==2 and 'TWO_WORLD_ENTRIES_SAVE_QUIT_PASS'in log and 'GENUINE_OPTIFINE_M5_LOADED'in log and 'NATIVE1080_AND_F8_MINECRAFT_RESIZE_PASS'in log
assert log.count('WORLD_FIXTURE GL_ERROR 0')==2 and 'OptiFine_1.8.9_HD_U_M5'in log and 'framebuffer=1920x1080'in log and 'SoundSystem shutting down'in log
for name in ['Dimension.java','LegacyFailureDiagnostics.java','LegacyLoader.java','LegacyRepairs.java','LegacyOptiFine.java','LegacyOptiFineImages.java','LegacyResolution.java']:
 source=next(Path(r['path'])for r in b['javaSources']if Path(r['path']).name==name);snapshot=next(Path(r['path'])for r in h['sources']if Path(r['path']).name==name);assert source.read_text()==snapshot.read_text(),name
official=Path('G:/OrbisCraft-Builds/optifine189-private/official-install-20261025T103156010456Z');download=json.loads((official/'receipt.json').read_text());assert download['exitCode']==0 and download['officialOriginalDownload'];oldSource=ROOT/'native/legacy-runtime-v225/LegacyOptiFine.java';newSource=ROOT/'native/legacy-runtime-v226/LegacyOptiFine.java';assert download['sourceSHA256']==bind(oldSource)['sha256'];assert oldSource.read_text(encoding='utf8')==newSource.read_text(encoding='utf8');prior=json.loads((ROOT/'artifacts/native-launcher-build-2.25-v4.json').read_text(encoding='utf8'));assert (classes/'org/ps4java/legacy/LegacyOptiFine.class').read_bytes()==(Path(prior['outputDirectory'])/'classes/org/ps4java/legacy/LegacyOptiFine.class').read_bytes()
derived=official/'content/optional/optifine189/minecraft-1.8.9-optifine-M5-local.jar';original=official/'content/optional/optifine189/OptiFine_1.8.9_HD_U_M5.jar';client=official/'content/shared/1.8.9/client.jar'
assert bind(original)['sha256']=='2739760a70fca6ae5c7dc817bcc6283f18f55e38fa23778da7f387a6b724b2c4'
assert hashlib.sha1(client.read_bytes()).hexdigest()=='3870888a6c3d349d3771a3e9d16c9bf5e076b908'
with zipfile.ZipFile(derived)as z:
 assert 'Config.class'in z.namelist() and 'net/minecraft/client/main/Main.class'in z.namelist()
 assert not any(n.upper().endswith(('.SF','.RSA','.DSA','.EC'))for n in z.namelist()if n.upper().startswith('META-INF/'))
 # Other than explicit adaptations, the genuine changed game bytes are retained.
 assert hashlib.sha256(z.read('bpo.class')).hexdigest()=='869d345907c9e49396f1214dcfe52f14509106b7f04fa80367cbc74914e10cbc'
proof=json.loads((ROOT/'artifacts/launcher-legacy-failure-reference-2.26-v3.json').read_text());assert proof['vanillaTransformationByteIdentical'] and proof['optifineTransformationByteIdentical']
for row in b['javaSources']+b['sources']:assert bind(row['path'])==row
# Verify the final-image-compiled installer rejects tampered input before patching or replacing anything.
out=Path('G:/OrbisCraft-Builds/optifine189-negative')/datetime.datetime.now(datetime.timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');(out/'content/shared/1.8.9').mkdir(parents=True);(out/'content/shared/1.8.9/client.jar').write_bytes(b'bad client');(out/'world-sentinel').write_bytes(b'unchanged')
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(k,None)
cmd=[str(ROOT/'.deps/jdk-17.0.16+8/bin/java.exe'),'-Xverify:all','-cp',str(classes),'org.ps4java.legacy.LegacyOptiFine',str(out/'content')];r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=20);(out/'rejected.log').write_text(r.stdout+r.stderr);assert r.returncode!=0 and 'input integrity mismatch'in r.stderr and (out/'world-sentinel').read_bytes()==b'unchanged'
target=ROOT/'artifacts/launcher-optifine-reference-2.26-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),host=bind(hostPath),installerClassByteIdenticalTo225=True,sourceLineEndingsOnlyChanged=True,officialDownload=bind(official/'receipt.json'),officialDownloadLog=bind(official/'install.log'),unchangedUpstreamJar=bind(original),privateDerivedJar=bind(derived),derivedGameNotForRedistribution=True,actualOriginalOptiFineTitleWorldSaveReloadPass=True,genuineM5Loaded=True,native1080AndF8HostPass=True,hostGlErrors=[0,0],authenticationAndOwnershipNotSpoofed=True,hostOfficialDemoOnly=True,physicalOptiFineVerified=False,physical1080Verified=False,negativeIntegrityCheck=dict(exitCode=r.returncode,log=bind(out/'rejected.log'),worldSentinelUnchanged=True),source=bind(__file__)),indent=2)+'\n');print(target)
