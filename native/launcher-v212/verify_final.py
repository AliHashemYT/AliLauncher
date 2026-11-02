from pathlib import Path
from datetime import datetime,timezone
import os,subprocess,json,hashlib
from common import ROOT,HERE,bind
out=Path('G:/OrbisCraft-Builds/launcher-final-review-2.12')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
buildPath=ROOT/'artifacts/native-launcher-build-2.12-v2.json';build=json.loads(buildPath.read_text());baseline=json.loads((ROOT/'artifacts/native-launcher-build-1.88-v4.json').read_text());current=Path(build['outputDirectory']);before=Path(baseline['outputDirectory']);jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
# The expensive full official install/repair test already passed. Reuse only when
# exact service bytecode and the installation algorithm remain bound to that test.
reuse=[]
for prefix in ['org/ps4java/services/Json','org/ps4java/services/TrustedHttps','org/ps4java/fabric/PreparePatchedClient','org/ps4java/fabric/InlineFabricHooks','org/ps4java/launch/GameplayPatches','org/ps4java/game/PaletteCodecCache']:
 parent=(before/'classes'/prefix).parent;stem=Path(prefix).name
 for old in parent.glob(stem+'*.class'):
  rel=old.relative_to(before/'classes');new=current/'classes'/rel;assert new.read_bytes()==old.read_bytes(),str(rel);reuse.append(dict(classPath=rel.as_posix(),sha256=bind(new)['sha256']))
old=(before/'java-source/OfficialGameInstall.java').read_text();new=(current/'java-source/OfficialGameInstall.java').read_text();message='"message","Official Minecraft 1.20.1 installed/repaired; saves untouched",'
def method(source,start):
 begin=source.index(start);brace=source.index('{',begin);i=brace+1;depth=1
 while depth:
  if source[i]=='{':depth+=1
  elif source[i]=='}':depth-=1
  i+=1
 return source[begin:i]
oldLoader=(before/'java-source/ChunkProfileLoader.java').read_text();newLoader=(current/'java-source/ChunkProfileLoader.java').read_text()
assert method(oldLoader,'public static byte[] instrumentIfPlanned')==method(newLoader,'public static byte[] instrumentIfPlanned')
assert method(oldLoader,'static byte[] instrument(')==method(newLoader,'static byte[] instrument(')
assert method(oldLoader,'private static MethodNode wrap(')==method(newLoader,'private static MethodNode wrap(')
assert new==old,'Installer algorithm changed beyond the reviewed UI completion message'
full=Path('H:/PS4-Java-Builds/launcher-integration-1.87/run-20261023T070645575613Z');assert json.loads((full/'official-install-state/reference-result.json').read_text())['corruptionDetectedAndRepaired']
seed=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());fabric=Path(seed['packageRoot'])/'runtime/fabric';cp=os.pathsep.join([str(current/'classes'),*(str(p)for p in fabric.glob('*.jar'))]);env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert r.returncode==0,p.read_text();print(label+' passed',flush=True)
refs=[HERE/'auth/AuthReference.java',HERE/'auth/HandoffReference.java',HERE/'auth/SessionPolicyReference.java',HERE/'auth/PlatformSessionReference.java',HERE/'services/ServicesReference.java'];classes=out/'classes'
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',classes,*refs],'compile-exact-final-reference')
cp=str(classes)+os.pathsep+cp;trust=json.loads((ROOT/'artifacts/launcher-trust-1.87-v1.json').read_text())['store']['path']
run([jdk/'java.exe','-Xverify:all','-Dps4java.trustStore='+trust,'-cp',cp,'org.ps4java.auth.AuthReference',out/'auth-state'],'actual-final-auth-protocol-vault-guard')
run([jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.HandoffReference'],'actual-final-Java-capability-rejection')
run([jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.SessionPolicyReference',out/'session-policy'],'first-QR-no-session-choice-explicit-vault-policy')
run([jdk/'java.exe','-Xmx256m','-Xverify:all','-cp',cp,'org.ps4java.services.ServicesReference',out/'services-state'],'actual-final-install-pack-rollback-fixtures')
run([jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.PlatformSessionReference'],'platform-account-codec-bounds-registration')
source=(current/'java-source/RealMinecraftStart.java').read_text();assert 'authorizeGameProcess'not in source and 'AccountSession.authorize'not in source and 'LauncherAccount.game' in source and 'TrustedHttps.configure' in source
platform=(HERE/'core/platform.cpp').read_text();assert platform.index('lc_services_startup(ROOT)')<platform.index('Display display;c=display.open()')
bootstrap=(current/'zero_bootstrap_gpu.cpp').read_text();assert bootstrap.count('JNI_CreateJavaVM(&vm')==1
assert 'orbiscraft_services_loop(env)'in bootstrap and 'orbiscraft_handoff_register(env)'in bootstrap
assert 'void lc_services_stop'not in (HERE/'core/services.cpp').read_text()
headers=(current/'minecraft_inputs.h').read_text()
assert '{PS4JAVA_MC_CONFIG_PATH,' not in headers and '/ps4-process-compat-classes/' in headers
assert 'OfficialGameInstall.verify' in source
main=(current/'main.c').read_text()
assert 'if(!exit_code){int c=orbiscraft_return_launcher' not in main
assert 'orbiscraft_launch_failure_screen(account_transfer)' in main
native=(HERE/'auth/handoff.cpp').read_text()
assert 'pipe(' not in native and 'shm_open(' in native and 'sceKernelMmap' in native
assert '--orbiscraft-account-fd=' not in native
assert 'orbiscraft_handoff_prepare' in platform and 'play_shared_handoff_precheck_failed' in platform
ui=(HERE/'auth/NativeAccountUi.java').read_text()
for method in ['confirmRegistration','sessionChoice']:
 body=ui[ui.index('public '+('boolean ' if method=='confirmRegistration' else 'int ')+method):]
 body=body[:body.index('\n    }')]
 assert 'choose(' not in body
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());assert len(pack['mods'])==49 and all(c['exitCode']==0 for c in pack['commands'])
assert 'github.com' in (current/'java-source/LauncherServicesWorker.java').read_text()
for row in build['sources']:
 assert bind(row['path'])==row,'Consumed native source drift'
result=dict(schema=1,status='PC_final_candidate_review_pass_physical_gates_pending',build=bind(buildPath),outputDirectory=str(out),commands=commands,oneJvmPerProcess=True,authenticationBeforeInstances=True,gameCannotStartDeviceCodeLogin=True,fullInstallerEvidence=bind(full/'official-install-state/reference-result.json'),publicHttpsEvidence=bind(full/'network.json'),unchangedClassBindings=reuse,installerChange='Installer and helper bytecode identical to the prior final validated candidate; ownership gate and integrity checks retained',consoleTested=False,nativeSharedMemoryTransferVerified=False,publicRedistributionReady=False)
(out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');target=ROOT/'artifacts/native-launcher-review-2.12-v2.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
