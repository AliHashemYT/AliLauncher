"""Compile the checked context adapter and real BSD x86 OS implementation."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-v4')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
  log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)))
  return r
 host=out/'test_context.exe';r=run([llvm/'clang++.exe','-std=c++17','-O2','-include','initializer_list',HERE/'test_context.cpp','-o',host],'host-compile');assert not r.returncode
 r=run([host],'host-context-checks');assert not r.returncode and 'C1_CONTEXT_CHECKS 97' in r.stdout,r.stdout
 ancestor=ROOT/'artifacts/hotspot-c1-orbis-slice-v3.json';old=json.loads(ancestor.read_text(encoding='utf-8'))
 row=next(r for r in old['units'] if Path(r['source']['path']).name=='os_bsd_x86.cpp')
 cmd=list(row['command']);cmd[1:1]=['-I',str(HERE)];cmd[cmd.index('-c')+1]=str(HERE/'os_bsd_x86.cpp');obj=out/'os_bsd_x86.o';cmd[cmd.index('-o')+1]=str(obj);r=run(cmd,'compile-orbis-x86-os')
 result=dict(schema=1,status='checked_x86_context_adapter_and_os_compile_attempt',ancestor=bind(ancestor),inputs=[bind(__file__),bind(HERE/'prepare.py'),bind(HERE/'context.hpp'),bind(HERE/'test_context.cpp'),bind(HERE/'os_bsd_x86.cpp')],hostChecks=97,osCompileCode=r.returncode,commands=commands,consoleSignalRecoveryTested=False,c1JavaMethodExecuted=False,zeroVmChanged=False)
 if not r.returncode:result['object']=bind(obj)
 target=ROOT/'artifacts/hotspot-c1-orbis-os-v4.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),osCompileCode=r.returncode)))
if __name__=='__main__':main()
