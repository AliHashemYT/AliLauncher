from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,zipfile,re
from PIL import Image
from common import ROOT,HERE,LLVM,bind
def main():
 target=ROOT/'artifacts/native-launcher-reference-1.85-v3.json';assert not target.exists();bp=ROOT/'artifacts/native-launcher-build-1.85-v4.json';b=json.loads(bp.read_text());base=json.loads(Path(b['baseline']['path']).read_text())
 out=Path('H:/PS4-Java-Builds/native-launcher-reference-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def run(c,label,cwd=None):
  c=list(map(str,c));r=subprocess.run(c,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout
 for row in b['sources']+b['javaSources']:assert bind(row['path'])==row,row['path']
 exe=out/'reference.exe'
 run([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'r4/store.cpp',HERE/'r4/ui.cpp',HERE/'r4/reference.cpp','-o',exe],'compile-exact-store-ui-reference')
 run([exe,(out/'state').as_posix(),HERE/'assets/font.bin'],'create_clone_ram_lock_trash_controller_keyboard',out)
 Image.open(out/'home.ppm').save(out/'home.png')
 # Compile and execute actual selected-instance boundary, not a Python mirror.
 JDK=ROOT/'.deps/jdk-17.0.16+8/bin';fixture=out/'java-state';fixture.mkdir()
 run([JDK/'javac.exe','-cp',b['observerJar']['path'],'-d',out,HERE/'InstanceSelectionReference.java'],'compile-instance-boundary-reference')
 run([JDK/'java.exe','-Xverify:all','-cp',str(out)+';'+b['observerJar']['path'],'org.ps4java.launch.InstanceSelectionReference',fixture],'isolation_logging_and_rejected_profiles')
 for key in ['activeJvmArchive','audioOutArchive','displayNativeBuild','wsiNativeBuild','lanNativeBuild']:assert b[key]==base[key]
 differences=[]
 with zipfile.ZipFile(base['observerJar']['path'])as old,zipfile.ZipFile(b['observerJar']['path'])as new:
  for n in old.namelist():
   if n.endswith('.class')and old.read(n)!=new.read(n):differences.append(n)
 assert differences==['org/ps4java/launch/RealMinecraftStart.class'],differences
 header=(Path(b['outputDirectory'])/'minecraft_inputs.h').read_text();oldheader=(Path(base['outputDirectory'])/'minecraft_inputs.h').read_text();pattern=r'\{("[^"]+"|PS4JAVA_MC_CONFIG_PATH),(\d+)ULL,"([a-f0-9]{64})"\}'
 oldrows=re.findall(pattern,oldheader);rows=re.findall(pattern,header);assert len(rows)==len(oldrows)==61
 changed=[(a,z)for a,z in zip(oldrows,rows)if a!=z];assert len(changed)==1 and changed[0][1][0]=='"/app0/runtime/ps4-real-minecraft-launch.jar"'
 main=(Path(b['outputDirectory'])/'main.c').read_text();assert main.index('orbiscraft_boot_game()')<main.index('ps4java_runtime_load()')<main.index('pthread_create(&thread')
 assert 'orbiscraft_return_launcher(exit_code)'in main
 result=dict(schema=1,status='native_frontend_and_selected_instance_boundary_PC_verified_hardware_lifecycle_pending',build=bind(bp),outputDirectory=str(out),commands=commands,uiImage=bind(out/'home.png'),javaBaselineChangedClasses=differences,all568VMArchiveMembersRetained=True,gpuAudioLanNativeDependenciesRetained=True,all61NativeInputGuardsRetained=True,changedGuardRows=changed,oneJvmPerProcess=True,freshProcessLifecyclePhysicallyVerified=False,gameplayControllerVerified=False,fabricBootVerified=False,modrinthNativeBrowserImplemented=False,mrpackNativeInstallImplemented=False,consoleTested=False,sources=[bind(HERE/'verify.py'),bind(HERE/'InstanceSelectionReference.java')])
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
