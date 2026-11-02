"""Compile/exercise real RX code on this x64 host and cross-compile Orbis objects."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/jit-execution-proof-reference-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/jit-execution-proof-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[];inputs={}
 def bind(p):v=binding(p);inputs[v['path']]=v;return v
 def run(c,name):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90);p=out/(name+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);return r.stdout
 bind(__file__);obj=out/'kernels.o';blob=out/'kernels.bin';run([LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-c',HERE/'kernels.S','-o',obj],'assemble-pinned-relocation-free-kernels');rel=run([LLVM/'llvm-readelf.exe','-r',obj],'verify-no-relocations');assert 'There are no relocations' in rel
 run([LLVM/'llvm-objcopy.exe','--dump-section=.text='+str(blob),obj],'extract-actual-machine-bytes');text=run([LLVM/'llvm-nm.exe','-n',obj],'kernel-offsets');symbols={name:int(address,16) for address,kind,name in re.findall(r'^([0-9a-fA-F]+)\s+([A-Za-z])\s+(\S+)$',text,re.M)}
 code=blob.read_bytes();assert 0<len(code)<1024;parts=['#ifndef PS4JAVA_PROOF_KERNEL_BYTES_H','#define PS4JAVA_PROOF_KERNEL_BYTES_H','static const unsigned char ps4java_proof_code[]={'+','.join(hex(x) for x in code)+'};']
 for name in ['constant','integer','branch','memory']:
  a=symbols['proof_'+name];b=symbols['proof_'+name+'_end'];assert 0<=a<b<=len(code);parts.append('#define PS4JAVA_PROOF_'+name.upper()+' '+str(a));parts.append('#define PS4JAVA_PROOF_'+name.upper()+'_BYTES '+str(b-a))
 parts.append('#endif');header=HERE/'kernels.h';assert header.read_text(encoding='utf-8')=='\n'.join(parts)+'\n';bind(header);bind(blob);bind(obj)
 host=out/'reference.exe';run([LLVM/'clang.exe','-std=c11','-O3','-fno-strict-aliasing','-fms-extensions',HERE/'proof.c',HERE/'host_reference-v2.c','-o',host],'compile-actual-host-execution-reference')
 cases=[]
 for mode in range(8):
  row=json.loads(run([host,str(mode)],'execute-mode-'+str(mode)));q=row['jitExecutionProof'];assert row['hostOnly'] and q['hotspotJitEnabled'] is False and q['javaObjectsTouched'] is False
  if mode==0:assert q['code']==0 and q['checks']==100 and q['executions']==121 and q['generatedCodeExecuted'] and q['guardBeginCode']==q['guardEndCode']==0
  if mode==1:assert q['mapRwCode']==12 and not q['generatedCodeExecuted']
  if mode==2:assert q['transitionRxCode']==13 and not q['generatedCodeExecuted']
  if mode==3:assert not q['queryCanaries'] and not q['generatedCodeExecuted']
  if mode==4:assert q['guardBeginCode']==16 and not q['generatedCodeExecuted']
  if mode==5:assert q['faultSignal']==4 and q['code']!=0 and q['guardEndCode']==0
  if mode==6:assert q['guardEndCode']==5 and q['code']!=0
  if mode==7:assert q['faultSignal']==0xc000001d and q['code']!=0 and q['guardEndCode']==0
  cases.append(row)
 session=json.loads((ROOT/'artifacts/gpu-java-window-build-1.63.json').read_text());bind(ROOT/'artifacts/gpu-java-window-build-1.63.json');compile_c=list(next(r['command'] for r in session['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='permission_probe.c'));targetobjs={}
 for name in ('proof.c','orbis.cpp'):
  c=list(compile_c);c[c.index('-c')+1]=str(HERE/name);output=out/(Path(name).stem+'.o');c[c.index('-o')+1]=str(output);c[1:1]=['-I',str(HERE)]
  if name.endswith('.cpp'):
   c=[x for x in c if x!='-std=gnu11'];c[1:1]=['-std=c++17','-fno-exceptions','-fno-rtti']
  run(c,'cross-compile-'+Path(name).stem);targetobjs[name]=bind(output)
  for line in Path(commands[-1]['log']['path']).read_text().splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 for n in ('proof.h','proof.c','orbis.cpp','host_reference-v2.c','kernels.S'):bind(HERE/n)
 result=dict(schema=1,status='actual_host_executable_code_correctness_benchmarks_and_orbis_cross_compile_passed',outputDirectory=str(out),sources={n:bind(HERE/n) for n in ('proof.h','proof.c','orbis.cpp','host_reference-v2.c','kernels.S','kernels.h')},builder=bind(__file__),targetObjects=targetobjs,machineCodeBytes=len(code),machineCodeSha256=hashlib.sha256(code).hexdigest(),kernelOffsets=symbols,checks=100,hostCases=cases,caseCount=len(cases),hostActualRwToRxAndCodeExecution=True,hostSignalsAreWindowsSeh=True,hostActualIllegalInstructionRecovered=True,negativeSyscallsInjected=True,orbisSignalGuardCrossCompiledOnly=True,consoleTested=False,hotspotJitEnabled=False,performanceImprovementMeasuredOnConsole=False,commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),outputDirectory=str(out))),flush=True)
if __name__=='__main__':main()
