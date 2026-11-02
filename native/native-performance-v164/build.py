"""Compile the sampled C adapter with the active native PS4 compile contract."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/native-performance-build-v164-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/native-performance-build-v164-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);rp=ROOT/'artifacts/gpu-java-window-build-1.63-safe.json';session=json.loads(rp.read_text());reference=ROOT/'artifacts/native-performance-reference-v164-v1.json';test=json.loads(reference.read_text());assert test['checks']==399 and test['caseCount']==41
inputs={};commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
def remember(p):row=bind(p);inputs[row['path']]=row;return row
for p in (__file__,rp,reference,HERE/'performance.c',HERE/'performance.h',HERE/'abi.h'):remember(p)
c=list(next(row['command'] for row in session['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='main.c'));c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(HERE/'performance.c');obj=out/'native_performance.o';c[c.index('-o')+1]=str(obj)
def run(c,name):
 c=list(map(str,c));remember(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=remember(log)));assert not p.returncode,str(log)
 for line in p.stderr.splitlines():
  m=re.fullmatch(r'\.+ (.+)',line)
  if m and Path(m[1]).is_file():remember(m[1])
 return p.stdout
run(c,'compile-native-performance');remember(obj);undefined=run([LLVM/'llvm-nm.exe','--undefined-only',obj],'actual-undefined-symbols');exports=run([LLVM/'llvm-nm.exe','--defined-only',obj],'actual-exports');provider=run([LLVM/'llvm-readelf.exe','--dyn-syms',ROOT/'.deps/openorbis-0.5.4/lib/libkernel.so'],'public-kernel-provider')
required=['getrusage','sceKernelGetCpuUsage','sceKernelGetThreadName','scePthreadGetaffinity']
for name in required:assert re.search(r'\b'+name+r'\b',undefined) and re.search(r'\b'+name+r'\b',provider),name
for name in ['ps4java_performance_processor_count','ps4java_native_performance_enable_thread_detail','ps4java_native_performance_sample','ps4java_native_performance_json']:assert re.search(r'\b'+name+r'\b',exports),name
remember(ROOT/'.deps/openorbis-0.5.4/lib/libkernel.so');result=dict(schema=1,status='target_native_self_cpu_io_affinity_adapter_compiled',object=remember(obj),source=remember(HERE/'performance.c'),header=remember(HERE/'performance.h'),abi=remember(HERE/'abi.h'),builder=remember(__file__),compileTemplate=remember(rp),hostReference=remember(reference),publicProvider=remember(ROOT/'.deps/openorbis-0.5.4/lib/libkernel.so'),requiredNativeProviders=required,bsdRusageBytes=144,paddedRusageBufferBytes=512,procStatsRecordBytes=40,procStatsCapacityRecords=3072,maxJavaThreadsExported=16,maxThreadNamesQueriedPerSample=256,threadDetailDefaultEnabled=False,processorCapMaximum=3,affinityChanged=False,consoleTested=False,gpuBusyMeasured=False,commands=commands,inputs=list(inputs.values()))
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),object=str(obj))),flush=True)
