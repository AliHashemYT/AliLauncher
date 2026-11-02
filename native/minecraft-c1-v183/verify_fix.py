from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,os,subprocess,re,hashlib
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.83-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.83-v2.json';b=json.loads(bp.read_text());base=json.loads(checked(b['baseline']).read_text());new=Path(b['outputDirectory']);old=Path(base['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.83')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,expected=0):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,expectedExitCode=expected,log=bind(log)));assert r.returncode==expected,str(log);print(label+' passed',flush=True);return r.stdout
 canonical=b['configurationRemote'];previous='/data/ps4java/performance-worlds/pregen-20261021t173123966252z/launch.properties'
 def manifest(folder):
  t=(folder/'minecraft_inputs.h').read_text();return re.findall(r'\{("[^"]+"|PS4JAVA_MC_CONFIG_PATH),(\d+)ULL,"([a-f0-9]{64})"\}',t)
 oldrows=manifest(old);rows=manifest(new);assert len(rows)==len(oldrows)==61
 changed=[]
 for a,z in zip(oldrows,rows):
  if a!=z:changed.append((a,z))
 assert len(changed)==1 and json.loads(changed[0][0][0])==previous and changed[0][1][0]=='PS4JAVA_MC_CONFIG_PATH'
 assert changed[0][1][1:]==(str(b['configurationInput']['local']['bytes']),b['configurationInput']['local']['sha256'])
 boot=(new/'zero_bootstrap_gpu.cpp').read_text();assert 'ps4java_mc_java(env,stage,PS4JAVA_MC_CONFIG_PATH,game_log)'in boot
 assert json.loads(re.search(r'#define PS4JAVA_MC_CONFIG_PATH ("[^"]+")',(new/'launch_profile.h').read_text())[1])==canonical
 with FTP(timeout=15)as ftp:
  ftp.connect('192.168.1.18',2121);ftp.login();actual=bytearray();ftp.retrbinary('RETR '+canonical,actual.extend)
 config=out/'actual-console-launch.properties';config.write_bytes(actual);assert bind(config)['sha256']==b['configurationInput']['local']['sha256'];assert len(actual)==b['configurationInput']['local']['bytes']
 assert ('gameDir=/data/ps4java/heap-experiments/heap2048-v182/game').encode()in actual
 for folder,label in [(old,'old182'),(new,'fixed183')]:
  fixture=out/(label+'.cpp');fixture.write_text('#include <errno.h>\n#define SESSION_BODY '+json.dumps(str(folder/'session.cpp').replace('\\','/'))+'\n#define ACTUAL_CALLER_PROFILE '+json.dumps(canonical)+'\n'+(HERE/'profile_reference.cpp').read_text())
  exe=out/(label+'.exe');run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I',folder,'-I',ROOT/'native/minecraft-interactive-v1','-I',ROOT/'native/minecraft-entry-probe-v2','-I',JDK/'include','-I',JDK/'include/win32',fixture,'-o',exe],'compile-'+label+'-actual-session')
  for case in (['old-182-reproduction']if label=='old182'else ['positive','wrong-profile','config-hash-failure','registration-failure']):run([exe,case],label+'-'+case)
 # Every Java, VM, GPU, audio, LAN payload/archive stays byte-identical to 1.82.
 assert b['minecraftLaunchPayloads']==base['minecraftLaunchPayloads']
 for name in ['activeJvmArchive','audioOutArchive','lanNativeBuild','displayNativeBuild','wsiNativeBuild']:assert b[name]==base[name];checked(b[name])
 for row in b['sources']+b['javaSources']:checked(row)
 link=next(x['command']for x in b['commands']if '-pie'in x['command']);assert not any('--wrap='+n in link for n in ['malloc','calloc','realloc','free','memalign'])
 a=run([LLVM/'llvm-nm.exe','--undefined-only',checked(base['executable'])],'baseline-native-imports');z=run([LLVM/'llvm-nm.exe','--undefined-only',checked(b['executable'])],'candidate-native-imports')
 assert {s.split()[-1]for s in a.splitlines()if s.split()}=={s.split()[-1]for s in z.splitlines()if s.split()}
 # Reused memory/real-Minecraft PC evidence is valid only for unchanged source/class bytes.
 references=[]
 for name in ['heap2048-reference-1.82-v2.json','heap2048-cardtable-reuse-1.82-v1.json','heap2048-final-equivalence-1.82-v1.json','game-exact-target-reference-1.82-v1.json','minecraft-c1-reference-1.82-v4.json']:
  p=ROOT/'artifacts'/name;r=json.loads(p.read_text());references.append(bind(p))
  for c in r.get('commands',[]):assert c['exitCode']==c.get('expectedExitCode',0);checked(c['log'])
 for name in ['direct_heap.cpp','orbis_heap.cpp','memory_census.cpp','budget.cpp']:
  oldsource=next(Path(c['command'][c['command'].index('-c')+1])for c in base['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name==name)
  assert (new/name).read_bytes()==oldsource.read_bytes(),name
 assert (new/'zero_bootstrap_gpu.cpp').read_text().count('-Dps4java.heap.probeMiB=')==1
 result=dict(schema=1,status='actual182_failure_reproduced_shared_profile_and_config_hash_fixed_PC_passed',build=bind(bp),outputDirectory=str(out),commands=commands,
  legacySuitesDefaultDisabled=True,oldProductionSessionMismatchReproduced=True,all61InputHashesRetained=True,actualConsoleConfigFullReadback=bind(config),
  callerAndGuardShareOneDefinition=True,modifiedConfigRejectedBeforeMinecraft=True,wrongProfileRejected=True,
  javaAndRuntimePayloadsUnchanged=True,all568JvmArchiveMembersUnchanged=True,workingGpuAudioLanUnchanged=True,kernelImportsUnchanged=True,
  unchangedMemoryAndJavaReferences=references,source=bind(__file__),fixture=bind(HERE/'profile_reference.cpp'),physicalPs4GameplayTested=False,heap2GiBSafe=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
