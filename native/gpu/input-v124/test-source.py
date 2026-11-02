"""Exercise production source open/close failures and compile its native imports."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';sdk=ROOT/'.deps/openorbis-0.5.4';dev=ROOT/'native/lwjgl/glfw/devices'
 out=Path('D:/PS4-Java-Builds/gpu-input-source-1.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[];env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def bind(p):r=binding(p);inputs[r['path']]=r;return r
 def run(cmd,name):
  cmd=list(map(str,cmd));bind(cmd[0]);r=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  if name.startswith('compile'):
   for line in r.stderr.splitlines():
    m=re.fullmatch(r'\.+ (.+)',line)
    if m:bind(m.group(1))
  return r.stdout
 bind(__file__);flags=['-std=gnu11','-O2','-g','-I',HERE,'-I',dev];objects=[]
 for name in ('orbis_source.c','source_reference.c'):
  p=HERE/name;bind(p);obj=out/(p.stem+'-host.o');run([llvm/'clang.exe',*flags,'-idirafter',sdk/'include','-H','-c',p,'-o',obj],'compile-host-'+p.stem);objects.append(bind(obj))
 exe=out/'input-source-reference.exe';run([llvm/'clang.exe',*[x['path'] for x in objects],'-static','-o',exe],'link');bind(exe)
 cases=[]
 for mode in [0,*range(1,13),201,202,203]:
  result=json.loads(run([exe,str(mode)],'execute-'+str(mode)));assert result['status']=='passed_production_orbis_input_source_reference';cases.append(dict(mode=mode,**result))
 target=[]
 for i,p in enumerate([HERE/'orbis_source.c',dev/'orbis_pad_source.c',dev/'orbis_hid_source.c',dev/'keyboard_loader.c']):
  bind(p);obj=out/(p.stem+'-orbis.o');run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-fPIC','-fno-stack-protector','-D__ORBIS__=1','-isysroot',sdk,'-isystem',sdk/'include',*flags,'-H','-c',p,'-o',obj],'compile-orbis-'+str(i));target.append(bind(obj))
 for row in inputs.values():assert binding(row['path'])==row
 r=dict(schema=1,status='passed_production_orbis_input_source_and_native_compile',outputDirectory=str(out),cases=cases,checks=sum(c['checks'] for c in cases),objects=target,inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,scope='Production factory with supplied public firmware calls.16 cases cover every open step, allowed already-initialized user service, repeated sessions, partial handles and all3 close failures. Native factory and unchanged previously tested readers/loader compile. No new physical device or GPU console claim.')
 path=ROOT/'artifacts/gpu-input-source-reference-1.24.json';assert not path.exists();path.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(status=r['status'],checks=r['checks'],report=str(path))))
if __name__=='__main__':main()
