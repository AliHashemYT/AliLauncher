"""GPU1.32 adds the host-tested support session to the verified1.31 runtime.

Inherited source bindings remain explicit. Actual linker inputs, compiler,
headers and new sources are freshly hashed here; the complete inherited source
closure is reverified by packaging/delivery before any console upload.
"""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:s=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=s)

def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.32.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/gpu-support-session-1.32')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,expected=None):
  key=str(Path(p).resolve())
  if key not in verified:
   x=binding(p)
   if key in inputs:assert inputs[key]==x,str(p)
   inputs[key]=x;verified.add(key)
  x=inputs[key]
  if expected:assert x==expected,str(p)
  return x
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.31.json');ref=read('minecraft-support-reference-v1.json');session=read('minecraft-support-session-reference-v1.json');objref=read('minecraft-support-orbis-object-v1.json');baseline=read('gpu-window-console-1.31-success.json')
 assert baseline['formalCollectorStatus']=='passed_java_gpu_window_correctness' and ref['combined']==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35)
 assert objref['source']==session['sessionSource'] and objref['status']=='compiled_actual_minecraft_support_orbis_jni_object' and len(session['cases'])==10
 for row in old['inputs']:
  key=str(Path(row['path']).resolve())
  if key in inputs:assert inputs[key]==row
  else:inputs[key]=row
 for report in (ref,session,objref):
  for row in report['inputs']:bind(row['path'],row)
 bind(objref['object']['path'],objref['object']);bind(old['activeJvmArchive']['path'],old['activeJvmArchive'])
 payloads={'runtime/ps4-minecraft-support-probe.jar':ref['probeJar']}
 prior_names={Path(row['path']).name for row in old['minecraftPayloads'].values()}
 for entry in ref['libraries']:
  row=entry['file'];name=Path(row['path']).name
  if name in prior_names:continue
  assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*\.jar',name)
  payloads['runtime/minecraft-libs/'+name]=row
 assert len(payloads)==14
 for row in payloads.values():bind(row['path'],row)
 build_id=str(uuid.uuid4());identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
 oldout=Path(old['outputDirectory'])
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
 class_path='/data/ps4java/gpu-probe/v132-'+build_id+'-class-load.log';class_option='-Xlog:class+load=info:file='+class_path+'::filecount=0'
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,name):
  c=list(map(str,c));bind(c[0]);execution=c;response=None
  if '-pie' in c:
   response=out/(name+'.rsp');args=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
  p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
  for line in p.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 replacements={};objects={}
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  original=oldout/name;bind(original);text=original.read_text().replace('1.31','1.32').replace('v131','v132')
  if name=='zero_bootstrap_gpu.cpp':
   oldlog=old['classLoadLogOption'].replace('v131','v132');assert text.count(oldlog)==1;text=text.replace(oldlog,class_option)
   anchor='extern "C" int ps4java_gpu_java_minecraft_libraries(struct JNIEnv_*,void (*)(const char*));';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\nextern "C" int ps4java_gpu_java_minecraft_support(struct JNIEnv_*,void (*)(const char*));')
   anchor='if(!r->code)r->code=ps4java_gpu_java_minecraft_libraries(env,stage);';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\n    if(!r->code)r->code=ps4java_gpu_java_minecraft_support(env,stage);')
   match=re.findall(r'"-Djava.class.path=([^"\n]+)"',text);assert len(match)==1
   text=text.replace('"-Djava.class.path='+match[0]+'"','"-Djava.class.path='+match[0]+':'+':'.join('/app0/'+rel for rel in payloads)+'"')
   anchor='        {const_cast<char*>("--add-modules=jdk.unsupported,java.management,java.logging"),nullptr},';assert text.count(anchor)==1
   text=text.replace(anchor,anchor+'\n        {const_cast<char*>("-Dio.netty.noUnsafe=true"),nullptr},\n        {const_cast<char*>("-Dio.netty.noPreferDirect=true"),nullptr},')
   preflight='\n'.join('    if(check_file("/app0/'+rel+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;' for rel,row in payloads.items())
   anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';assert text.count(anchor)==1;text=text.replace(anchor,preflight+'\n'+anchor)
  elif name=='main.c':
   anchor='extern void ps4java_gpu_java_minecraft_libraries_json(FILE*);';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\nextern void ps4java_gpu_java_minecraft_support_json(FILE*);')
   anchor='ps4java_gpu_java_minecraft_libraries_json(out);';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'ps4java_gpu_java_minecraft_support_json(out);')
  source=out/name;source.write_text(text);bind(source)
  command=list(next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(original)))
  command=[str(out) if x==str(oldout) else x for x in command];command[command.index('-c')+1]=str(source);previous=command[command.index('-o')+1];obj=out/(source.stem+'.o');command[command.index('-o')+1]=str(obj)
  run(command,'compile-'+source.stem);objects[name]=bind(obj);replacements[previous]=str(obj)
 elf=out/'gpu-support-session.elf';replacements[old['executable']['path']]=str(elf)
 command=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
 for a,b in replacements.items():assert command.count(a)==1;command[command.index(a)]=b
 command.insert(command.index(old['activeJvmArchive']['path'])+1,objref['object']['path'])
 for a in command:
  if Path(a).is_file():bind(a)
 run(command,'strict-support-session-link');bind(elf)
 report={k:v for k,v in old.items() if k not in ('inputs','commands')}
 report.update(appVersion='1.32',probe='native-java-gpu-window-v132',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(x['path'],x['path'])) for x in old['sessionObjects']]+[objref['object']],baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.31.json'),classLoadLogPath=class_path,classLoadLogOption=class_option,supportReference=bind(ROOT/'artifacts/minecraft-support-reference-v1.json'),supportSessionReference=bind(ROOT/'artifacts/minecraft-support-session-reference-v1.json'),supportObjectBuild=bind(ROOT/'artifacts/minecraft-support-orbis-object-v1.json'),supportSource=objref['source'],supportObject=objref['object'],supportPayloads=payloads,supportProbeJar=ref['probeJar'],supportLibraryCount=28,supportAddedLibraryCount=13,supportExpectedMask=63,supportExpectedChecks=35,nettyAllocationPolicy='Explicit heap preference and Unsafe disabled for bounded diagnostic',inheritedSourceClosureReverifiedDuringLink=False,completeSourceClosureReverificationRequiredBeforeDelivery=True,commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='GPU1.32 retains exact510-member VM/image/4347 JNI bindings and adds six support groups/35 assertions after original library41 and before GPU/font/input/audio. Fresh binary inputs and dependencies verified; packaging must reverify all inherited sources. No actual game/auth/network/TLS/JNA/OSHI or new console result.')
 for key in verified:assert binding(key)==inputs[key]
 target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target),version='1.32')))

if __name__=='__main__':main()
