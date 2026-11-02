"""Compile real pinned x86/C1 units against Orbis; never replace the Zero VM."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 basepath=ROOT/'artifacts/hotspot-world-o3-safe-v3.json';base=json.loads(basepath.read_text(encoding='utf-8'))
 old=next(x for x in base['units'] if x['member']=='cpu-zero-zeroInterpreter_zero.o')
 source=ROOT/'.deps/openjdk17-bsd/src/hotspot'
 flags=old['command'][:old['command'].index('-c')]
 flags=[x.replace('bsd_zero','bsd_x86').replace('ARCH_zero','ARCH_x86').replace('CPU=_zero','CPU=_x86').replace('cpu\\zero','cpu\\x86').replace('cpu/zero','cpu/x86') for x in flags if x!='-DZERO' and not x.startswith('-DZERO_LIBARCH')]
 flags+=['-DCOMPILER1','-DCLIENT']
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 units=['share/c1/c1_Compilation.cpp','share/c1/c1_GraphBuilder.cpp','cpu/x86/c1_LIRAssembler_x86.cpp','cpu/x86/templateInterpreterGenerator_x86.cpp','os_cpu/bsd_x86/os_bsd_x86.cpp','cpu/x86/sharedRuntime_x86_64.cpp']
 def compile(relative):
  src=source/relative;obj=out/(relative.replace('/','-')[:-4]+'.o');cmd=flags+['-c',str(src),'-o',str(obj)]
  result=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
  log=obj.with_suffix('.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
  row=dict(source=bind(src),command=cmd,exitCode=result.returncode,log=bind(log))
  if not result.returncode:row['object']=bind(obj)
  print(json.dumps(dict(unit=relative,exitCode=result.returncode,log=str(log))),flush=True);return row
 with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(compile,units))
 report=dict(schema=1,status='actual_x86_c1_cross_compile_slice_not_a_linked_or_running_vm',sourceCommit='4393b4c31a406bdf46aea1c092c1828846a5b962',script=bind(__file__),baseline=bind(basepath),units=rows,zeroVmChanged=False,workingGameChanged=False,c1JavaMethodExecuted=False,ps4C1Verified=False,scope='This isolates real compiler/template/OS build failures. Successful objects do not establish x86 VM startup, Java compilation, compiled frame GC/safepoints or playable performance.')
 target=ROOT/'artifacts/hotspot-c1-orbis-slice-v1.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),successes=sum(r['exitCode']==0 for r in rows))))
if __name__=='__main__':main()
