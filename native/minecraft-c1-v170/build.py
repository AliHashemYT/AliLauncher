"""Correct target-source selection, retain all prior runtime and game fixes."""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,os,shlex,shutil,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def definitions(archive):
 text=subprocess.check_output([str(LLVM/'llvm-nm.exe'),'--defined-only','--extern-only','--print-file-name',str(archive)],text=True,encoding='utf-8');owners=collections.defaultdict(list)
 for line in text.splitlines():
  fields=line.split()
  if len(fields)>=4 and fields[-2].isupper()and fields[-2]not in('W','V','U'):owners[fields[-1]].append(fields[0])
 return text,{symbol:values for symbol,values in owners.items()if len(values)>1}

def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.70-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.69-v3.json';base=json.loads(bp.read_text());previous=Path(base['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.70')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 commands=[];build=str(uuid.uuid4());inputs=[bind(bp)];objects={};replacements={}
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,label,timeout=300):
  c=list(map(str,c));execution=c
  if '-pie'in c:
   parts=[x.replace('\\','/')for x in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in parts)+'\n');assert shlex.split(rsp.read_text())==parts;execution=[c[0],'@'+str(rsp)]
  p=subprocess.run(execution,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def compile(source,name,cmd):
  inputs.append(bind(source));c=[s.replace(str(previous),str(out))for s in cmd];c[1:1]=['-I',str(out)];c[c.index('-c')+1]=str(source);obj=out/(name+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+name);return bind(obj)
 def template(name):return list(next(c['command']for c in base['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name==name))
 def members(a):return subprocess.check_output([str(LLVM/'llvm-ar.exe'),'t',str(a)],text=True).splitlines()
 ancestor=Path(base['activeJvmArchive']['path']);assert bind(ancestor)==base['activeJvmArchive'];inputs.append(bind(ancestor));archive=out/'libhotspot-orbis-c1-amd64-only.a';shutil.copyfile(ancestor,archive)
 before=members(ancestor);removed=[m for m in before if m.endswith('_x86_32.o')]
 assert sorted(removed)==['cpu-x86-universalNativeInvoker_x86_32.o','cpu-x86-universalUpcallHandler_x86_32.o','cpu-x86-vtableStubs_x86_32.o']
 text,duplicates=definitions(ancestor);(out/'archive-before-symbols.log').write_text(text);assert len(duplicates)==8 and all(any('_32.o:'in p for p in values)for values in duplicates.values())
 run([LLVM/'llvm-ar.exe','d',archive,*removed],'remove-unintended-32-bit-generators')
 after=members(archive);assert len(after)==568 and after==[m for m in before if m not in removed]
 text,remaining_duplicates=definitions(archive);(out/'archive-after-symbols.log').write_text(text);assert not remaining_duplicates,remaining_duplicates
 # Verify every retained member rather than replacing only the crash symbol;
 # this also preserves the native FPE, C1 GC, signal and heap-policy changes.
 retained=[]
 for member in after:
  a=subprocess.check_output([str(LLVM/'llvm-ar.exe'),'p',str(ancestor),member]);b=subprocess.check_output([str(LLVM/'llvm-ar.exe'),'p',str(archive),member]);assert a==b,member
  retained.append(dict(member=member,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))

 # Package the new Java regression with the existing observer; the original
 # game and its signed JAR are never edited.
 sources=[Path(s['path'])for s in base['javaSources']]+[HERE/'C1Dispatch.java']
 classes=out/'bridge-classes';image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());jmods=Path(image['outputDirectory'])/'jmods'
 run([JDK/'javac.exe','--system','none','--module-path',jmods,'--add-modules','java.management','-XDstringConcat=inline','-d',classes,*sources],'compile-observer-and-dispatch-regression')
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-observer-and-dispatch-regression');bridge=bind(jar);priorjar=base['observerJar']
 # Host semantics on the exact target class bytes, then inspect real host C1
 # nmethods. Host JNI inspection is explicitly skipped, not called success31.
 host=[]
 for mode in ('interpreter','c1'):
  xml=out/'dispatch-host-c1.xml'
  opts=['-Xint']if mode=='interpreter'else['-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=1000','-XX:UseAVX=0','-XX:-UseFMA','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml)]
  text=run([JDK/'java.exe','-Xms8m','-Xmx1024m','-XX:+UseSerialGC',*opts,'-Dps4java.c1.hostReference=true','-cp',classes,'org.ps4java.perf.C1Dispatch'],'host-dispatch-'+mode)
  row=json.loads(next(l.split(' ',1)[1]for l in text.splitlines()if l.startswith('C1_DISPATCH_HOST ')));assert row==dict(result=1,checks=16392,nullChecks=3,checksum=2503898681344,hostReference=True,nativeInspectionSkipped=True);host.append(row)
 import xml.etree.ElementTree as ET
 nm=[r.attrib for r in ET.parse(xml).iter('nmethod')if r.attrib.get('method','').startswith('org.ps4java.perf.C1Dispatch compiled')]
 for name in ('compiledVirtual','compiledInterface','compiledHash'):assert any(r.get('method','').split(' ')[1]==name and r.get('compiler')=='c1'and r.get('level')=='1'for r in nm),name

 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','minecraft_inputs.h'):
  t=(previous/name).read_text(encoding='utf-8').replace(base['buildId'],build)
  if name=='minecraft_inputs.h':t=edit(t,str(priorjar['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,priorjar['sha256'],bridge['sha256'])
  (out/name).write_text(t,encoding='utf-8')
 for name in ('main.c','fault.c','zero_bootstrap_gpu.cpp','telemetry.c','codecache.cpp'):
  t=(previous/name).read_text(encoding='utf-8').replace('1.69','1.70').replace('v169','v170').replace(base['buildId'],build);dest=out/name;dest.write_text(t,encoding='utf-8');cmd=template(name if name not in('telemetry.c','codecache.cpp')else'main.c'if name=='telemetry.c'else'zero_bootstrap_gpu.cpp')
  if name=='codecache.cpp':cmd=next(c['command']for c in base['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name=='codecache.cpp')
  row=compile(dest,dest.stem,cmd);objects[name]=row
  prior=base['objects'].get(name,base['objects'].get(dest.stem));assert prior,name;replacements[prior['path']]=row['path']
 mcsource=ROOT/'native/minecraft-interactive-v1/session.cpp';initial=json.loads((ROOT/'artifacts/gpu-java-window-build-1.63.json').read_text());cmd=next(c['command']for c in initial['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name=='session.cpp');row=compile(mcsource,'minecraft_session',cmd);replacements[base['objects']['minecraft_session']['path']]=row['path'];objects['minecraft_session']=row
 t=Path(base['metadataSource']['path']).read_text().replace('v169','v170').replace('1.69','1.70')
 t='extern "C" int ps4java_c1_dispatch_validate(struct JNIEnv_*,void(*)(const char*));\n'+t
 t=edit(t,'  if(!validation_code)validation_code=ps4java_c1_game_register(env);','  if(!validation_code)validation_code=ps4java_c1_dispatch_validate(env,stage);\n  if(!validation_code)validation_code=ps4java_c1_game_register(env);')
 status=out/'game_status.cpp';status.write_text(t);cmd=base['revisionCommands'][0]['command'];row=compile(status,'game_status',cmd);replacements[base['metadataObject']['path']]=row['path'];objects['game_status']=row
 row=compile(HERE/'dispatch.cpp','dispatch',cmd);objects['dispatch']=row
 link=list(next(c['command']for c in base['revisionCommands']if '-pie'in c['command']))
 replacements[base['activeJvmArchive']['path']]=str(archive);elf=out/'minecraft-c1.elf'
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(str(archive)):link.index(str(archive))]=[objects['dispatch']['path']];link[link.index('-o')+1]=str(elf)
 link.append('--Map='+str(out/'link.map'));run(link,'strict-amd64-only-minecraft-c1-link',600)
 maptext=(out/'link.map').read_text(encoding='utf-8');assert 'cpu-x86-vtableStubs_x86_64.o' in maptext and 'cpu-x86-vtableStubs_x86_32.o'not in maptext
 # A symbol owner check makes wrong-architecture selection a build failure.
 for symbol in ('_ZN11VtableStubs18create_vtable_stubEi','_ZN11VtableStubs18create_itable_stubEi'):
  assert sum(symbol in l for l in text.splitlines())>=0 # final ELF checked below
 symbols=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only',elf],'final-defined-symbols')
 for name in ('_ZN11VtableStubs18create_vtable_stubEi','_ZN11VtableStubs18create_itable_stubEi'):assert sum(l.split()[-1]==name for l in symbols.splitlines()if l.split())==1
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 result=dict(base);result.update(schema=1,status='actual_Minecraft_C1_with_confirmed_AMD64_dispatch_selection_fix_console_pending',appVersion='1.70',buildId=build,outputDirectory=str(out),executable=bind(elf),objects=objects,activeJvmArchive=bind(archive),baseline=bind(bp),archiveMemberCount=568,removedWrongArchitectureMembers=removed,changedArchiveMembers=[],retainedMembersByteIdentical=retained,duplicateStrongSymbolsBefore=duplicates,duplicateStrongSymbolsAfter=remaining_duplicates,archiveBeforeSymbols=bind(out/'archive-before-symbols.log'),archiveAfterSymbols=bind(out/'archive-after-symbols.log'),linkMap=bind(out/'link.map'),minecraftLaunchPayloads=payloads,observerJar=bridge,javaSources=[bind(s)for s in sources],metadataSource=bind(status),metadataObject=objects['game_status'],sources=[bind(p)for p in out.iterdir()if p.suffix in('.h','.c','.cpp')]+[bind(HERE/'dispatch.cpp'),bind(__file__)],commands=commands,inputs=inputs,dispatchHostReferences=host,dispatchHostC1Methods=nm,dispatchHostC1Xml=bind(xml),dispatchExpectedChecksum=2503898681344,dispatchNativeInspectionRequired=True,minecraftPerformanceImprovementMeasured=False,consoleTested=False)
 # Prevent stale revision fields from misleading downstream builders.
 for key in ('revisionCommands','revisionOutputDirectory','baselineCandidate','revisionBuilder'):result.pop(key,None)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
