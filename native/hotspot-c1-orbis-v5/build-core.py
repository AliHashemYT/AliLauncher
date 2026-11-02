"""Recompile shared VM units for x86/C1; never mix Zero-layout VM objects."""
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def flags_for(command):
 c=command[:command.index('-c')]
 c=[x.replace('bsd_zero','bsd_x86').replace('ARCH_zero','ARCH_x86').replace('CPU=_zero','CPU=_x86').replace('cpu\\zero','cpu\\x86').replace('cpu/zero','cpu/x86') for x in c if x not in ('-DZERO','-H') and not x.startswith('-DZERO_LIBARCH')]
 c[1:1]=['-include',str(ROOT/'native/hotspot-c1-orbis-v3/bytes_compat.hpp')]
 c+=['-DCOMPILER1','-DCLIENT'];return c
def main():
 bp=ROOT/'artifacts/hotspot-world-o3-safe-v3.json';base=json.loads(bp.read_text(encoding='utf-8'))
 cp=ROOT/'artifacts/hotspot-c1-orbis-slice-v3.json';compiled=json.loads(cp.read_text(encoding='utf-8'))
 op=ROOT/'artifacts/hotspot-c1-orbis-os-v4.json';ported=json.loads(op.read_text(encoding='utf-8'));assert ported['osCompileCode']==0
 out=Path('D:/PS4-Java-Builds/hotspot-c1-orbis-core-v5')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 reusable=[x for x in compiled['units'] if not x['exitCode']];reused_sources={str(Path(x['source']['path']).resolve()) for x in reusable};rows=[]
 for x in reusable:assert bind(x['object']['path'])==x['object']
 assert bind(ported['object']['path'])==ported['object']
 units=[]
 for u in base['units']:
  member=u['member'];name=u['source']['path'].replace('\\','/')
  if member.startswith(('cpu-zero-','os_cpu-bsd_zero-','share-interpreter-zero-')):continue
  assert '-c' in u['command']
  units.append(dict(member=member,source=Path(u['source']['path']),command=flags_for(u['command'])))
 source=ROOT/'.deps/openjdk17-bsd/src/hotspot'
 flags=flags_for(next(x['command'] for x in base['units'] if x['member']=='cpu-zero-zeroInterpreter_zero.o'))
 extras=sorted((source/'cpu/x86').glob('*.cpp'))+sorted((source/'cpu/x86/gc/shared').glob('*.cpp'))+sorted((source/'os_cpu/bsd_x86').glob('*.cpp'))
 extras+=[source/'share/interpreter'/name for name in ['templateInterpreter.cpp','templateInterpreterGenerator.cpp','templateTable.cpp']]
 seen={str(u['source'].resolve()) for u in units}
 for src in extras:
  relative=src.relative_to(source).as_posix()
  if str(src.resolve()) in seen or str(src.resolve()) in reused_sources or src.name.startswith('c2_') or src.name=='os_bsd_x86.cpp':continue
  seen.add(str(src.resolve()));units.append(dict(member=relative.replace('/','-')[:-4]+'.o',source=src,command=flags))
 def compile(u):
  obj=out/u['member'];cmd=list(u['command'])+['-c',str(u['source']),'-o',str(obj)]
  try:r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);code=r.returncode;output=r.stdout+r.stderr
  except subprocess.TimeoutExpired as e:code=124;output='Compile timeout\n'+str(e)
  log=obj.with_suffix('.log');log.write_text(output,encoding='utf-8')
  row=dict(member=u['member'],source=bind(u['source']),command=cmd,exitCode=code,log=bind(log))
  if not code:row['object']=bind(obj)
  print(json.dumps(dict(member=u['member'],exitCode=code)),flush=True);return row
 with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(compile,units))
 report=dict(schema=1,status='separate_x86_c1_core_compilation_inventory_not_executed_vm',script=bind(__file__),baseline=bind(bp),c1Slice=bind(cp),osAdapter=bind(op),units=rows,reusedX86Objects=[x['object'] for x in reusable]+[ported['object']],compiled=sum(r['exitCode']==0 for r in rows),failed=sum(r['exitCode']!=0 for r in rows),zeroLayoutObjectsReused=0,workingZeroArchiveChanged=False,linked=False,c1JavaMethodExecuted=False,compiledGcSafepointsTested=False,consoleTested=False)
 target=ROOT/'artifacts/hotspot-c1-orbis-core-v5.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),compiled=report['compiled'],failed=report['failed'])))
if __name__=='__main__':main()
