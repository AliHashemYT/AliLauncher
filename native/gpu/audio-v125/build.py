"""Add source-generated Java security configuration to the unchanged1.22 worker."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,struct,subprocess,uuid
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=d)
def main():
 inputs={};commands=[]
 def bind(p,row=None):
  p=Path(p).resolve();key=str(p)
  if key in inputs:
   if row:assert inputs[key]==row,str(p)
   return inputs[key]
  v=binding(p)
  if row:assert v==row,str(p)
  inputs[key]=v;return v
 def read(name):
  p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.24.json');java=read('gpu-stb-java-build-1.25.json');polling=read('gpu-input-java-build-1.25.json');security=read('gpu-security-reference-1.23.json');input_ref=read('gpu-input-reference-1.24.json');source_ref=read('gpu-input-source-reference-1.24.json')
 assert security['status']=='passed_generated_bsd_security_and_missing_config_reference' and security['missingConfigReproduced'] and security['generatedConfigSha256VectorPassed']
 assert old['staticBindings']==4273 and polling['dataWorkerAndResourcesUnchanged'] and polling['status']=='compiled_and_inspected_actual_java_gpu_input_polling'
 for data in (old,java,security,input_ref,source_ref,polling):
  for row in data['inputs']:bind(row['path'],row)
 out=Path('D:/PS4-Java-Builds/gpu-java-security-1.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def run(cmd,name):
  cmd=list(map(str,cmd));bind(cmd[0]);execution=cmd;response=None
  if name.startswith('strict'):
   response=out/(name+'.rsp');args=[x.replace('\\','/') for x in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[cmd[0],'@'+str(response)]
  p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,executionCommand=execution,responseFile=binding(response) if response else None,exitCode=p.returncode,log=bind(log)))
  assert p.returncode==0,(name,str(log))
  if name.startswith('compile'):
   for line in p.stderr.splitlines():
    m=re.fullmatch(r'\.+ (.+)',line)
    if m:bind(m.group(1))
  return p.stdout
 bind(__file__);identity=out/'identity.h';build_id=str(uuid.uuid4())
 identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
 oldout=Path(old['outputDirectory']);header=out/'gpu_stb_core_inputs.h';header.write_bytes((oldout/header.name).read_bytes());bind(header)
 changed={};objects={}
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  prior=oldout/name;bind(prior);src=out/name;text=prior.read_text().replace('1.24','1.25').replace('v124','v125')
  if name=='zero_bootstrap_gpu.cpp':
   for key,target in [('javaWindowJar','ps4-java-gpu-window.jar'),('javaStbSessionJar','ps4-java-gpu-stb.jar')]:
    prior_jar=old[key];new_jar=polling['jars'][key]
    before='check_file("/app0/runtime/'+target+'",'+str(prior_jar['bytes'])+',"'+prior_jar['sha256']+'"'
    after='check_file("/app0/runtime/'+target+'",'+str(new_jar['bytes'])+',"'+new_jar['sha256']+'"'
    assert text.count(before)==1; text=text.replace(before,after)
  src.write_text(text);bind(src)
  cmd=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(prior)))
  cmd=[str(out) if x==str(oldout) else x for x in cmd];cmd[cmd.index('-c')+1]=str(src);oldobj=cmd[cmd.index('-o')+1];obj=out/(src.stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+src.stem);objects[name]=bind(obj);changed[oldobj]=str(obj)
 src=Path(java['nativeSource']['path']);bind(src);cmd=list(next(c['command'] for c in commands if '-c' in c['command'] and c['command'][c['command'].index('-c')+1].endswith('zero_bootstrap_gpu.cpp')));cmd[cmd.index('-c')+1]=str(src);obj=out/'stb_session.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-stb_session');objects['stb_session.cpp']=bind(obj)
 oldobj=next(r['path'] for r in old['sessionObjects'] if Path(r['path']).name=='stb_session.o');changed[oldobj]=str(obj)
 elf=out/'gpu-java-security.elf';changed[old['executable']['path']]=str(elf)
 cmd=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
 assert cmd.count(old['glfwArchive']['path'])==1;cmd[cmd.index(old['glfwArchive']['path'])]=input_ref['archive']['path']
 for obj in source_ref['objects']:assert cmd.count(obj['path'])==1,'Preserved input object must be linked once'
 for module in ('ScePad','SceUserService','SceKeyboard','SceMouse'):
  flag='-l'+module
  bind(ROOT/'.deps/openorbis-0.5.4/lib'/('lib'+module+'.so'))
  if flag not in cmd:cmd.append(flag)
 for a,b in changed.items():assert cmd.count(a)==1,a;cmd[cmd.index(a)]=b
 for x in cmd:
  if Path(x).is_file():bind(x)
 run(cmd,'strict-java-gpu-security-link');bind(elf)
 symbols=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined-symbols');names={x.split()[-1] for x in symbols.splitlines() if len(x.split())>=3};runtime=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());jni=set(re.findall(r'\{"([^"\n]+)"',Path(runtime['tableSource']['path']).read_text()));assert len(jni)==4273 and jni<=names and set(old['nativeEntrypointRetention']['symbols'])<=names
 data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7];assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
 r={k:v for k,v in old.items() if k not in ('inputs','commands')}
 r.update(appVersion='1.25',probe='native-java-gpu-window-v125',buildId=build_id,outputDirectory=str(out),executable=binding(elf),identityHeader=binding(identity),mainObject=objects['main.c'],bootstrapSource=binding(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[binding(changed.get(x['path'],x['path'])) for x in old['sessionObjects']],stbJavaBuild=binding(ROOT/'artifacts/gpu-stb-java-build-1.25.json'),javaWindowJar=polling['jars']['javaWindowJar'],javaStbSessionJar=polling['jars']['javaStbSessionJar'],inputPollingBuild=binding(ROOT/'artifacts/gpu-input-java-build-1.25.json'),securityReference=binding(ROOT/'artifacts/gpu-security-reference-1.23.json'),glfwArchive=input_ref['archive'],gpuInputBuild=binding(ROOT/'artifacts/gpu-input-reference-1.24.json'),gpuInputSourceBuild=binding(ROOT/'artifacts/gpu-input-source-reference-1.24.json'),inputConfiguredBeforeVm=True,securityFile=security['securityFile'],securityConfigPreflight=True,compiledTlsBytes=tls[0][6],baselineSession=binding(ROOT/'artifacts/gpu-java-window-build-1.24.json'),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Retain1.24 native input/GPU/STB/OpenAL/security and4273 JNI mappings. Both Java window fixtures now call actual event polling after creation and before each frame. New JAR SHA/size preflights.1.24 handles closed but fixtures never polled; full delivered collector remains unchanged. New console result pending.')
 for row in inputs.values():assert binding(row['path'])==row
 target=ROOT/'artifacts/gpu-java-window-build-1.25.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.25.json').exists();target.write_text(json.dumps(r,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=r['status'],report=str(target))))
if __name__=='__main__':main()
