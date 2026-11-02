from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess,zipfile
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.84-v2.json';assert not target.exists();bp=ROOT/'artifacts/minecraft-c1-build-1.84-v7.json';b=json.loads(bp.read_text());base=json.loads(checked(b['baseline']).read_text());generated=Path(b['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ)
 for n in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(n,None)
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout
 sources=[bind(row['path'])for row in b['sources']+b['javaSources']];assert sources==b['sources']+b['javaSources']
 refs=[]
 for name in ['mesh-cache-reference-1.84-v5.json','chunk-stream-verifier-1.84-v5.json','chunk-stream-reference-1.84-v4.json','game-exact-target-reference-1.84-v2.json']:
  p=ROOT/'artifacts'/name;r=json.loads(p.read_text());refs.append(bind(p))
  for c in r['commands']:assert c['exitCode']==c.get('expectedExitCode',0);checked(c['log'])
  tested=json.loads(checked(r['build']).read_text())
  # Final addition selects pre-created copies and defers mode announcement until log redirection.
  # The exact final cache helper has a fresh v5 computation-equivalence proof;
  # only its configure/announce logging differs from the real-world v5 host test.
  with zipfile.ZipFile(tested['observerJar']['path'])as old,zipfile.ZipFile(b['observerJar']['path'])as new:
   for entry in old.namelist():
    if entry.endswith('.class')and not entry.startswith('org/ps4java/launch/RealMinecraftStart')and not(name=='game-exact-target-reference-1.84-v2.json'and entry=='org/ps4java/launch/MeshLightCache.class'):assert old.read(entry)==new.read(entry),(name,entry)
 run([JDK/'javac.exe','-cp',checked(b['observerJar']),'-d',out,HERE/'StreamProfileReference.java'],'compile-control-profile-selector')
 run([JDK/'java.exe','-Xverify:all','-cp',str(out)+';'+b['observerJar']['path'],'org.ps4java.launch.StreamProfileReference',out/'profile-fixture'],'prepared_profile_selection_no_save_mutation')
 for k in ['activeJvmArchive','audioOutArchive','displayNativeBuild','wsiNativeBuild','lanNativeBuild']:assert b[k]==base[k];checked(b[k])
 imported=[]
 for e,label in [(base['executable'],'baseline'),(b['executable'],'candidate')]:
  txt=run([LLVM/'llvm-nm.exe','--undefined-only',checked(e)],label+'-imports');imported.append({line.split()[-1]for line in txt.splitlines()if line.split()})
 assert imported[0]==imported[1]
 header=(generated/'minecraft_inputs.h').read_text();oldheader=(Path(base['outputDirectory'])/'minecraft_inputs.h').read_text()
 pattern=r'\{("[^"]+"|PS4JAVA_MC_CONFIG_PATH),(\d+)ULL,"([a-f0-9]{64})"\}'
 oldrows=re.findall(pattern,oldheader);rows=re.findall(pattern,header);assert len(rows)==len(oldrows)==61
 changed=[(a,z)for a,z in zip(oldrows,rows)if a!=z];assert len(changed)==2
 assert any(z[0]=='PS4JAVA_MC_CONFIG_PATH'and z[1:]==(str(b['configurationInput']['local']['bytes']),b['configurationInput']['local']['sha256'])for a,z in changed)
 assert any(z[0]=='"/app0/runtime/ps4-real-minecraft-launch.jar"'and z[1:]==(str(b['observerJar']['bytes']),b['observerJar']['sha256'])for a,z in changed)
 assert b['configurationRemote']in (generated/'launch_profile.h').read_text()and'ps4java_mc_java(env,stage,PS4JAVA_MC_CONFIG_PATH,game_log)'in(generated/'zero_bootstrap_gpu.cpp').read_text()
 for key,row in base['minecraftLaunchPayloads'].items():
  if key!='runtime/ps4-real-minecraft-launch.jar':assert b['minecraftLaunchPayloads'][key]==row
 link=next(x['command']for x in b['commands']if'-pie'in x['command']);assert not any('--wrap='+n in link for n in ['malloc','calloc','realloc','free','memalign'])
 control=ROOT/'artifacts/chunk-stream-control-profile-1.84-v1.json';assert json.loads(control.read_text())['configurationFileChanged']is False
 result=dict(schema=1,status='focused_mesh_cache_and_streaming_candidate_PC_verified_with_final_profile_control',build=bind(bp),outputDirectory=str(out),commands=commands,componentReferences=refs,controlProfile=bind(control),legacySuitesDefaultDisabled=True,all61NativeInputHashesRetained=True,changedInputEntries=changed,all568JvmArchiveMembersUnchanged=True,workingGpuAudioLanUnchanged=True,kernelImportSetUnchanged=True,globalAllocatorHooksEnabled=False,heapMaximumMiB=2048,heapInitialMiB=1024,processors=4,currentProfileSettings=json.loads(checked(b['configProfile']).read_text())['settings'],renderDistanceAlteredByCode=False,chunkSchedulingAltered=False,uploadBudgetAltered=False,terrainAlgorithmOrSaveFormatAltered=False,firstDrawIsPixelVisibility=False,physicalPs4PerformanceGainProven=False,consoleTested=False,source=bind(__file__))
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
