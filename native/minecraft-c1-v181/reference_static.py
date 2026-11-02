from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re,zipfile
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'
target=ROOT/'artifacts/chunk-profile-static-1.81-v1.json';assert not target.exists()
bp=ROOT/'artifacts/minecraft-c1-build-1.81-v5.json';b=json.loads(bp.read_text(encoding='utf-8'));out=Path('D:/PS4-Java-Builds/chunk-static-1.81')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
jar=Path(b['observerJar']['path']);assert bind(jar)==b['observerJar']
run([JDK/'bin/javac.exe','-cp',jar,'-d',out,HERE/'CoarseFixture.java',HERE/'WrapperReference.java'],'compile-real-wrapper-fixture')
execution=run([JDK/'bin/java.exe','-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-Dps4java.chunk.profile=true','-cp',str(out)+';'+str(jar),'org.ps4java.launch.WrapperReference',out/'org/ps4java/launch/CoarseFixture.class'],'wide-monitor-futures-error-and-hash-guards')
assert 'WRAPPER_REFERENCE_PASS'in execution
base=json.loads(Path(b['baseline']['path']).read_text(encoding='utf-8'));old=Path(base['objects']['registry']['path']).with_suffix('.cpp');new=Path(b['outputDirectory'])/'zero-builtin-table.cpp'
oldrows={x for x in re.findall(r'\{"([^\"]+)"',old.read_text(encoding='utf-8'))};newrows=re.findall(r'\{"([^\"]+)"',new.read_text(encoding='utf-8'))
assert len(newrows)==len(set(newrows))and newrows==sorted(newrows)
assert set(newrows)-oldrows=={'Java_java_net_DatagramPacket_init','Java_org_ps4java_launch_ChunkTimings_threadCpuNanos'}|{'Java_org_ps4java_launch_TransitionHooks_'+n for n in ['screenBegin','screenAssigned','screenEnd','frameBegin','frameEnd']}and oldrows<=set(newrows)
image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'));jmod=Path(image['outputDirectory'])/'jmods/java.base.jmod'
with zipfile.ZipFile(jmod)as z:
 p=out/'DatagramPacket.class';p.write_bytes(z.read('classes/java/net/DatagramPacket.class'))
 declarations=run([JDK/'bin/javap.exe','-p','-s',p],'actual-source-built-packet-fields')
 for name in ['address','port','buf','offset','length','bufLength']:assert re.search(r'\b'+name+r';',declarations)
 assert 'native void init();'in declarations
 for name in ['ClassNode','MethodNode'] :assert 'classes/jdk/internal/org/objectweb/asm/tree/'+name+'.class'in z.namelist()
for k in ['activeJvmArchive','audioOutArchive','displayNativeBuild','wsiNativeBuild','lanNativeBuild']:assert b[k]==base[k]
exe=out/'transition-reference.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',JDK/'include','-I',JDK/'include/win32',HERE/'transition_reference.c','-o',exe],'compile-real-native-transition-ring')
assert 'TRANSITION_REFERENCE_PASS'in run([exe],'actual-ring-nesting-failures-frame-eligibility-and-acknowledgements')
result=dict(schema=1,status='actual_production_jar_wrapper_semantics_and_native_registry_verified',build=bind(bp),commands=commands,execution=execution.strip(),priorNativeRowsPreserved=len(oldrows),addedRows=sorted(set(newrows)-oldrows),tableSorted=True,wideSlotsReferenceExceptionMonitorAndFuturePreserved=True,targetAsmClassesPresent=True,actualPacketClass=bind(p),fixtureSources=[bind(HERE/'CoarseFixture.java'),bind(HERE/'WrapperReference.java')],nativeVm568MembersUnchanged=True,consoleTested=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
