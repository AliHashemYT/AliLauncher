"""Build the actual C1 compiler/code-generator slice; retain OS port failures."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 baseline=ROOT/'artifacts/hotspot-c1-orbis-slice-v1.json';old=json.loads(baseline.read_text(encoding='utf-8'))
 flags=old['units'][0]['command'][:old['units'][0]['command'].index('-c')]
 flags=[x for x in flags if x!='-H'];flags[1:1]=['-include',str(HERE/'bytes_compat.hpp')]
 source=ROOT/'.deps/openjdk17-bsd/src/hotspot'
 files=sorted((source/'share/c1').glob('*.cpp'))+sorted((source/'cpu/x86').glob('c1_*.cpp'))
 files += [source/p for p in ['cpu/x86/assembler_x86.cpp','cpu/x86/macroAssembler_x86.cpp','cpu/x86/sharedRuntime_x86_64.cpp','cpu/x86/stubGenerator_x86_64.cpp','cpu/x86/templateInterpreterGenerator_x86.cpp','cpu/x86/interpreterRT_x86_64.cpp','cpu/x86/templateTable_x86.cpp','cpu/x86/vm_version_x86.cpp','os_cpu/bsd_x86/os_bsd_x86.cpp']]
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 def compile(src):
  relative=src.relative_to(source).as_posix();obj=out/(relative.replace('/','-')[:-4]+'.o');cmd=flags+['-c',str(src),'-o',str(obj)]
  result=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
  log=obj.with_suffix('.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
  row=dict(source=bind(src),command=cmd,exitCode=result.returncode,log=bind(log))
  if not result.returncode:row['object']=bind(obj)
  print(json.dumps(dict(unit=relative,exitCode=result.returncode)),flush=True);return row
 with ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(compile,files))
 successful=[r['object']['path'] for r in rows if not r['exitCode']]
 archive=out/'libhotspot-c1-slice.a';llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
 subprocess.run([str(llvm/'llvm-ar.exe'),'rcs',str(archive),*successful],check=True)
 result=dict(schema=1,status='actual_pinned_c1_x86_objects_compiled_not_linked_or_running_vm',ancestor=bind(baseline),script=bind(__file__),compatibilityHeader=bind(HERE/'bytes_compat.hpp'),sourceCommit=old['sourceCommit'],units=rows,archive=bind(archive),objectCount=len(successful),failedCount=len(rows)-len(successful),zeroVmChanged=False,c1JavaMethodExecuted=False,ps4C1Verified=False,scope='Real compiler/backend/template objects. This archive omits the full x86 VM and validated Orbis fault/compiled-frame/GC/safepoint/code-cache integration. Never link it into the Zero archive or call this a functioning C1 runtime.')
 target=ROOT/'artifacts/hotspot-c1-orbis-slice-v2.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),successful=len(successful),failed=result['failedCount'])))
if __name__=='__main__':main()
