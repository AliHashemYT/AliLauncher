"""Actual GLFW GPU/input references and a strict link with the retained JVM/GPU/audio."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 inputs={};commands=[]
 def bind(p,expected=None):
  p=Path(p).resolve();key=str(p)
  if key not in inputs:inputs[key]=binding(p)
  r=inputs[key]
  if expected:assert r['sha256']==expected['sha256'] and ('bytes' not in expected or r['bytes']==expected['bytes']),str(p)
  return r
 def read(name):
  p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
 native=read('glfw34-native-build.json');old=read('gpu-java-window-build-1.23.json');gpu=read('gpu-glfw-v117-native-build.json')
 assert native['sourceCommit']=='7b6aead9fb88b3623e3b3725ebb42670cbe4c579'
 src=Path(native['outputDirectory'])/'source';sdk=ROOT/'.deps/openorbis-0.5.4';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
 mesa=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
 devices=ROOT/'native/lwjgl/glfw/devices';prior=ROOT/'native/gpu/glfw-v117'
 out=Path('D:/PS4-Java-Builds/gpu-input-1.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def run(cmd,name):
  cmd=list(map(str,cmd));bind(cmd[0]);actual=cmd;response=None
  if name=='strict-native-link':
   response=out/(name+'.rsp');args=[x.replace('\\','/') for x in cmd[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);actual=[cmd[0],'@'+str(response)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,executionCommand=actual,exitCode=r.returncode,log=bind(log)))
  assert r.returncode==0,(name,str(log))
  if name.startswith('compile'):
   for line in r.stderr.splitlines():
    m=re.fullmatch(r'\.+ (.+)',line)
    if m:bind(m.group(1))
  return r.stdout
 bind(__file__)
 common=['context','init','input','monitor','platform','vulkan','window','egl_context','osmesa_context','null_init','null_monitor','null_window','null_joystick']
 files=[src/'src'/(n+'.c') for n in common]
 for p in files:
  expected=next(r for r in native['inputs'] if r['path']==str((ROOT/'.deps/glfw-3.4/src'/p.name).resolve()));bind(expected['path'],expected);assert p.read_text()==Path(expected['path']).read_text()
 adapters=[HERE/'platform.c',prior/'static_egl.c',HERE/'gamepad.c',devices/'hid_hooks.c',HERE/'input_lifecycle.c']
 includes=['-I',src/'src','-I',src/'include','-I',devices,'-I',HERE,'-I',mesa]
 flags=['-std=gnu11','-O2','-g','-DEGL_STATIC_LIBRARY',*includes]
 objects=[]
 for i,p in enumerate(files+[src/'src/win32_thread.c',src/'src/win32_time.c',*adapters,prior/'reference.c',HERE/'reference.c']):
  bind(p);obj=out/('host-'+str(i)+'-'+p.stem+'.o');extra=['-Dmain=gpu_reference_main'] if p==prior/'reference.c' else []
  run([llvm/'clang.exe',*flags,*extra,'-H','-c',p,'-o',obj],'compile-host-'+str(i));objects.append(bind(obj))
 exe=out/'gpu-input-reference.exe';run([llvm/'clang.exe',*[x['path'] for x in objects],'-static','-Wl,--wrap=_glfwConnectNull','-Wl,--wrap=glfwInit','-Wl,--wrap=glfwTerminate','-o',exe],'link-reference');bind(exe)
 results={}
 for name,args in [('integration',[]),('close-failure',['--close-failure'])]:
  output=run([exe,*args],'execute-'+name);results[name]=[json.loads(line) for line in output.splitlines() if line.startswith('{')]
 assert results['integration'][-1]['status']=='passed_actual_glfw_gpu_input_lifecycle'
 assert results['close-failure'][-1]['status']=='passed_gpu_input_close_failure_quarantine'
 target=[];nativeflags=['--target=x86_64-pc-freebsd12-elf','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-D_GNU_SOURCE=1','-isysroot',sdk,'-isystem',sdk/'include']
 for i,p in enumerate(files+[src/'src/posix_thread.c',ROOT/'native/lwjgl/glfw/v34/orbis_time.c',*adapters]):
  bind(p);obj=out/('orbis-'+str(i)+'-'+p.stem+'.o');run([llvm/'clang.exe',*nativeflags,*flags,'-H','-c',p,'-o',obj],'compile-orbis-'+str(i));target.append(bind(obj))
 archive=out/'libglfw_orbis_gpu_input.a';run([llvm/'llvm-ar.exe','rcs',archive,*[x['path'] for x in target]],'archive');bind(archive)
 symbols=run([llvm/'llvm-nm.exe','--defined-only','--extern-only',archive],'inspect-exports');exports=set(re.findall(r'\bT\s+(glfw\w+)\s*$',symbols,re.M));assert set(native['actualJavaFunctionNames'])<=exports
 cmd=list(next(c['command'] for c in old['commands'] if '-pie' in c['command']));assert cmd.count(gpu['archive']['path'])==1;bind(gpu['archive']['path'],gpu['archive']);cmd[cmd.index(gpu['archive']['path'])]=str(archive)
 elf=out/'gpu-input-layout.elf';cmd[cmd.index('-o')+1]=str(elf);assert '--no-undefined' in cmd and '--allow-multiple-definition' not in cmd
 for arg in cmd:
  if Path(arg).is_file():bind(arg)
 run(cmd,'strict-native-link');bind(elf)
 for r in inputs.values():assert binding(r['path'])==r
 result=dict(schema=1,status='passed_actual_glfw_gpu_input_and_strict_native_link',outputDirectory=str(out),sourceCommit=native['sourceCommit'],referenceResults=results,archive=binding(archive),strictLink=binding(elf),requiredJavaFunctions=len(native['actualJavaFunctionNames']),missingJavaFunctions=[],objects=target,inputs=list(inputs.values()),commands=commands,consoleTested=False,configuredPhysicalSourceInExecutable=False,nativePlay=False,scope='Actual pinned GLFW/EGL routing with unchanged HID dispatcher and input-only gamepad adapter. Supplied input tests execute callbacks, disconnect release, repeated init/terminate, partial open and failed-close quarantine. New native archive strictly links into retained1.23 JVM/GPU/STB/OpenAL layout; its old entry point does not configure physical input. No package or integrated console claim.')
 targetreport=ROOT/'artifacts/gpu-input-reference-1.24.json';assert not targetreport.exists();targetreport.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(targetreport.read_bytes());print(json.dumps(dict(status=result['status'],report=str(targetreport))))
if __name__=='__main__':main()
