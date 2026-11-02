"""Relink the frozen1.20 session with scoped OpenAL kernel semaphores."""
from datetime import datetime,timezone
import hashlib,json,os,shlex,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent

def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=d)

def main():
 inputs={};commands=[]
 def bind(p,row=None):
  value=binding(p)
  if row:assert value==row,str(p)
  if value['path'] in inputs:assert inputs[value['path']]==value
  inputs[value['path']]=value;return value
 def read(n):
  path=ROOT/'artifacts'/n;bind(path);return json.loads(path.read_text())
 old=read('gpu-java-window-build-1.20.json');sem=read('gpu-openal-semaphore-build-1.21.json');ref=read('gpu-openal-semaphore-reference-1.21.json')
 assert sem['status']=='compiled_private_openal_native_semaphore_candidate' and not sem['globalSdkInterposition'] and sem['semAbiBytes']==32 and len(sem['changedMembers'])==3
 assert sem['originalArchive']==old['audioOutArchive'] and sem['adapterAlreadyProvidedByVmArchive'] and sem['existingAdapterConsoleVerified']
 assert ref['status']=='passed_scoped_openal_callback_and_error_reference'
 for report in (old,sem,ref):
  for row in report['inputs']:bind(row['path'],row)
 out=Path('D:/PS4-Java-Builds/gpu-java-audio-1.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def run(cmd,name):
  cmd=list(map(str,cmd));bind(cmd[0]);execute=cmd;response=None
  if name.startswith('strict'):
   response=out/(name+'.rsp');args=[a.replace('\\','/') for a in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execute=[cmd[0],'@'+str(response)]
  p=subprocess.run(execute,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,executionCommand=execute,responseFile=binding(response) if response else None,exitCode=p.returncode,log=bind(log)))
  if p.returncode:raise ValueError(name+' failed '+str(log))
  if name.startswith('compile'):
   import re
   for line in p.stderr.splitlines():
    m=re.fullmatch(r'\.+ (.+)',line)
    if m:bind(m.group(1))
  return p.stdout
 bind(__file__);build_id=str(uuid.uuid4());identity=out/'identity.h'
 identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
 oldout=Path(old['outputDirectory']);changed={};objects={}
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  oldsrc=oldout/name;bind(oldsrc);src=out/name;src.write_text(oldsrc.read_text().replace('1.20','1.21').replace('v120','v121'));bind(src)
  cmd=list(next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(oldsrc)))
  cmd=[str(out) if a==str(oldout) else a for a in cmd];cmd[cmd.index('-c')+1]=str(src);oldobj=cmd[cmd.index('-o')+1];obj=out/(src.stem+'.o');cmd[cmd.index('-o')+1]=str(obj)
  run(cmd,'compile-'+src.stem);objects[name]=bind(obj);changed[oldobj]=str(obj)
 # Keep every VM, Java fixture, provider, GPU archive and other object unchanged.
 command=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']))
 changed[old['audioOutArchive']['path']]=sem['audioOutArchive']['path'];elf=out/'gpu-java-audio.elf';changed[old['executable']['path']]=str(elf)
 for original,replacement in changed.items():assert command.count(original)==1,original;command[command.index(original)]=replacement
 for arg in command:
  if Path(arg).is_file():bind(arg)
 run(command,'strict-java-gpu-audio-link');bind(elf)
 defined=run([llvm/'llvm-nm.exe','--defined-only',elf],'defined-symbols');names={line.split()[-1] for line in defined.splitlines() if len(line.split())>=3}
 runtime=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());import re
 assert len(set(re.findall(r'\{"([^"\n]+)"',Path(runtime['tableSource']['path']).read_text())))==4057
 assert set(old['nativeEntrypointRetention']['symbols'])<=names and set(sem['adapterSymbols'])<=names
 data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);tls=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7];assert len(tls)==1 and tls[0][7]==32 and tls[0][5]==tls[0][6] and tls[0][6]%32==0
 report={k:v for k,v in old.items() if k not in ('inputs','commands')}
 report.update(appVersion='1.21',probe='native-java-gpu-window-v121',buildId=build_id,outputDirectory=str(out),executable=binding(elf),identityHeader=binding(identity),mainObject=objects['main.c'],bootstrapSource=binding(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[objects['zero_bootstrap_gpu.cpp'],*old['sessionObjects'][1:-1],objects['fault.c']],audioOutArchive=sem['audioOutArchive'],audioOutBaselineArchive=sem['originalArchive'],audioSemaphoreRuntimeBuild=binding(ROOT/'artifacts/gpu-openal-semaphore-build-1.21.json'),audioSemaphoreReference=binding(ROOT/'artifacts/gpu-openal-semaphore-reference-1.21.json'),audioSemaphoreTraceManifest=sem['traceManifest'],audioSemaphoresScoped=True,audioOnlyChangedMembers=sem['changedMembers'],compiledTlsBytes=tls[0][6],baselineSession=binding(ROOT/'artifacts/gpu-java-window-build-1.20.json'),commands=commands,inputs=list(inputs.values()),consoleTested=False,crashRootCauseConfirmed=False,audioCrashFixed=False,nativePlay=False,scope='Candidate scopes the complete OpenAL semaphore lifecycle to the existing real PS4 kernel adapter and adds deinit/event-thread observation. All other1.20 objects and Java/runtime/GPU inputs remain unchanged. Hardware cleanup and crash resolution pending.')
 for row in inputs.values():assert binding(row['path'])==row
 target=ROOT/'artifacts/gpu-java-window-build-1.21.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.21.json').exists();target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
