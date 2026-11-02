"""Check real host C1 XML evidence and compile the target nmethod inspector."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/hotspot-c1-validation-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];env=dict(os.environ)
 for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(key,None)
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'));jmods=Path(image['outputDirectory'])/'jmods';classes=out/'classes'
 run([jdk/'javac.exe','--system','none','--module-path',jmods,'-XDstringConcat=inline','-d',classes,HERE/'C1Validation.java'],'compile-target-class')
 jar=out/'ps4-c1-validation.jar';run([jdk/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-probe')
 baseline=run([jdk/'java.exe','-Xint','-Dps4java.c1.hostReference=true','-cp',classes,'org.ps4java.perf.C1Validation'],'host-interpreter-reference')
 xml=out/'host-c1.xml';candidate=run([jdk/'java.exe','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=100','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-XX:CompileCommand=compileonly,org/ps4java/perf/C1Validation.kernel','-Dps4java.c1.hostReference=true','-cp',classes,'org.ps4java.perf.C1Validation'],'host-actual-c1')
 def metric(text):return json.loads(next(l.split(' ',1)[1] for l in text.splitlines() if l.startswith('C1_VALIDATION ')))
 a,b=metric(baseline),metric(candidate);assert a['checks']==b['checks']==144 and a['result']==b['result']==3 and a['checksum']==b['checksum'] and a['nativeMethodStatus']==b['nativeMethodStatus']==-1
 methods=[e.attrib for e in ET.parse(xml).iter('nmethod') if e.attrib.get('method')=='org.ps4java.perf.C1Validation kernel (II)I'];assert methods and all(m.get('compiler')=='c1' and m.get('level')=='1' for m in methods)
 base=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text(encoding='utf-8'));spec=importlib.util.spec_from_file_location('corebuilder',ROOT/'native/hotspot-c1-orbis-v5/build-core.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder);flags=builder.flags_for(next(u['command'] for u in base['units'] if u['member']=='zero-hotspot-primitives.o'))
 objects=[]
 for name in ['status.cpp','session.cpp']:
  obj=out/(Path(name).stem+'.o');run(flags+['-c',HERE/name,'-o',obj],'compile-target-'+name);objects.append(bind(obj))
 result=dict(schema=1,status='real_host_c1_checked_and_target_validation_harness_cross_compiled',script=bind(__file__),sources=[bind(HERE/n) for n in ['C1Validation.java','status.cpp','session.cpp']],probeJar=bind(jar),targetObjects=objects,hostInterpreter=a,hostC1=b,hostC1NmethodRecords=methods,hostC1Xml=bind(xml),commands=commands,targetRequiredResult=7,targetRequiredNativeMethodStatus=31,targetNativeStatusBits=dict(methodResolved=1,hasNmethod=2,compLevelSimple=4,compiledByC1=8,inUse=16),targetNativeInspectionTested=False,ps4CompiledJavaMethodExecuted=False,c1VmStartedOnPs4=False,gameplayImprovementClaimed=False,scope='Real Java method compiles with desktop C1; target inspector requires an installed in-use level1 C1 nmethod. Host runs explicitly skip target-native inspection and return3, never7. Target must pass first Java/JNI integer compilation before expanding into GC/safepoint and game integration.')
 target=ROOT/'artifacts/hotspot-c1-validation-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),hostChecksum=a['checksum'],targetObjects=len(objects))))
if __name__=='__main__':main()
