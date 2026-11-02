"""Cross-compile the real expanded C1 probe and verify desktop reference runs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,struct,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
METHODS=[('compiledInt','(II)I'),('compiledLong','(JJ)J'),('compiledFloat','(FF)F'),('compiledDouble','(DD)D'),('compiledLongDiv','(JJ)J'),('compiledDiv','(II)I'),('compiledArray','([II)I'),('compiledField','(Lorg/ps4java/perf/C1Validation$Node;)I'),('compiledObjects','(Lorg/ps4java/perf/C1Validation$Holder;I)J'),('compiledGcFrame','([Ljava/lang/Object;Z)I'),('compiledNative','(I)I'),('compiledSynchronized','(Lorg/ps4java/perf/C1Validation$ThreadState;)I'),('compiledWorker','(Lorg/ps4java/perf/C1Validation$ThreadState;IZ)V'),('compiledWork','(II)J'),('compiledConvert','(D)J')]
PHASES=[('baseline',1,288,144,[0]),('numbers',1,496,496,[1,2,3,14]),('exceptions',1,9,9,[4,5,6,7]),('objects',1,258,258,[8,10]),('gc',31,5,5,[8,9,10]),('threads',1,8,8,[0,10,11,12]),('benchmark',1,5,5,[13,15])]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def bytecode_methods(path):
 data=Path(path).read_bytes();offset=0
 def take(n):
  nonlocal offset
  b=data[offset:offset+n];assert len(b)==n;offset+=n;return b
 def u2():return int.from_bytes(take(2),'big')
 def u4():return int.from_bytes(take(4),'big')
 assert take(4)==b'\xca\xfe\xba\xbe';take(4);count=u2();pool={};i=1
 while i<count:
  tag=take(1)[0]
  if tag==1:pool[i]=take(u2()).decode('utf-8')
  elif tag in [3,4,9,10,11,12,17,18]:take(4)
  elif tag in [5,6]:take(8);i+=1
  elif tag in [7,8,16,19,20]:take(2)
  elif tag==15:take(3)
  else:raise ValueError(tag)
  i+=1
 take(6);take(2*u2())
 def attrs():
  rows={}
  for _ in range(u2()):name=pool[u2()];rows[name]=take(u4())
  return rows
 for _ in range(u2()):take(6);attrs()
 methods={}
 for _ in range(u2()):
  access=u2();name=pool[u2()];desc=pool[u2()];a=attrs()
  if 'Code' in a:
   body=a['Code'];size=int.from_bytes(body[4:8],'big');methods[(name,desc)]=body[8:8+size]
 return methods
def main():
 target=ROOT/'artifacts/hotspot-c1-validation-v8.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/hotspot-c1-validation-v8')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(key,None)
 def run(c,label,timeout=180):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'));jmods=Path(image['outputDirectory'])/'jmods';classes=out/'classes'
 run([jdk/'javac.exe','--system','none','--module-path',jmods,'-XDstringConcat=inline','-d',classes,HERE/'C1Validation.java'],'compile-target-class')
 codes=bytecode_methods(classes/'org/ps4java/perf/C1Validation.class');a=codes[('compiledWork','(II)J')];b=codes[('interpretedWork','(II)J')];assert a==b and len(a)>20
 jar=out/'ps4-c1-validation.jar';run([jdk/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-probe')
 baseline=run([jdk/'java.exe','-Xint','-Xmx64m','-XX:+UseSerialGC','-Dps4java.c1.hostReference=true','-cp',classes,'org.ps4java.perf.C1Validation'],'host-interpreter-reference')
 xml=out/'host-c1.xml';candidate=run([jdk/'java.exe','-Xmx64m','-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=100','-XX:UseAVX=0','-XX:-UseFMA','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-XX:CompileCommand=compileonly,org/ps4java/perf/C1Validation.compiled*','-Dps4java.c1.hostReference=true','-cp',classes,'org.ps4java.perf.C1Validation'],'host-actual-c1')
 def metric(text):return json.loads(next(l.split(' ',1)[1] for l in text.splitlines() if l.startswith('C1_EXPANDED_HOST ')))
 i,c=metric(baseline),metric(candidate);assert i['stages']==c['stages']==7 and i['checksum']==c['checksum']==531600759969 and i['hostReference'] and c['hostReference'] and not i['targetNativeInspection'] and not c['targetNativeInspection']
 records=[e.attrib for e in ET.parse(xml).iter('nmethod') if e.attrib.get('method','').startswith('org.ps4java.perf.C1Validation ')]
 for name,desc in METHODS:
  found=[r for r in records if r.get('method')=='org.ps4java.perf.C1Validation '+name+' '+desc];assert found and all(r.get('compiler')=='c1' and r.get('level')=='1' for r in found),name
 assert not any(' interpretedWork ' in r.get('method','') for r in records)
 base=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text(encoding='utf-8'));spec=importlib.util.spec_from_file_location('corebuilder',ROOT/'native/hotspot-c1-orbis-v5/build-core.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder);flags=builder.flags_for(next(u['command'] for u in base['units'] if u['member']=='zero-hotspot-primitives.o'))
 objects=[]
 for name in ['status.cpp','session.cpp']:
  obj=out/(Path(name).stem+'.o');run(flags+['-c',HERE/name,'-o',obj],'compile-target-'+name);objects.append(bind(obj))
 result=dict(schema=1,status='expanded_C1_host_references_verified_target_harness_cross_compiled',script=bind(__file__),sources=[bind(HERE/n) for n in ['C1Validation.java','status.cpp','session.cpp']],outputDirectory=str(out),probeJar=bind(jar),targetObjects=objects,hostInterpreter=i,hostC1=c,hostC1NmethodRecords=records,hostC1Xml=bind(xml),identicalLoopBytecode=dict(bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),methods=['compiledWork(II)J','interpretedWork(II)J']),commands=commands,requiredCompileCommand='compileonly,org/ps4java/perf/C1Validation.compiled*',nativeEntry='ps4java_c1_validate(JNIEnv*,FILE*)',requiredNativeStatus=31,interpretedReferenceStatus=1,expectedCompiledMethodMask=32767,methods=[dict(id=n,name=name,descriptor=desc,expectedStatus=31) for n,(name,desc) in enumerate(METHODS)]+[dict(id=15,name='interpretedWork',descriptor='(II)J',expectedStatus=1)],expectedStages=[dict(index=n,name=name,result=result,checks=checks,checksAfterCompilation=post,methodIds=ids) for n,(name,result,checks,post,ids) in enumerate(PHASES)],benchmark=dict(iterations=65536,rounds=5,checksum=531600759969,sameVm=True,alternatingOrder=True,outerLoopMustBeCompiled=True,gameplayImprovementClaimed=False),gcProof=dict(nativeCountersActual=True,oldOwnerAndExplicitYoungValueRequired=True,youngCountDeltaRequired=True,fullCollectionCountUnchanged=True,pressureLimitBytes=33554432,concurrentPureJavaWorkers=2,workerHeartbeatDeltaRequired=True,rootOnlyCompiledLocals=True),nativeThreadIdentityErrorsRequired=0,threadIdentityGuard='JNIenv-derived JavaThread equals Thread::current_or_null and ThreadLocalStorage::thread',hostNativeInspectionsSkipped=True,ps4ExpandedSuiteExecuted=False,gameplayVerified=False,scope='Host interpreter and C1 results verify semantic oracle and byte-identical loop reference; native-specific GC/generation/method status proof is skipped on host and remains mandatory on PS4. No target speedup or game integration claimed.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),targetObjects=len(objects),probeJar=bind(jar),methods=len(METHODS))))
if __name__=='__main__':main()
