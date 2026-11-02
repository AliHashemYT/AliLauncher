"""Execute actual new VM startup gates with injected native dependency failures."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,re,hashlib,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def load(p,n):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 target=ROOT/'artifacts/minecraft-direct-vm-policy-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-direct-vm-policy-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  r=binding(p)
  if row:assert r==row,str(p)
  inputs[r['path']]=r;return r
 bind(__file__);bp=ROOT/'artifacts/hotspot-game-direct-v1.json';bind(bp);build=json.loads(bp.read_text())
 unit=next(u for u in build['units'] if u['member']=='zero-hotspot-primitives.o');bind(unit['source']['path'],unit['source']);production=Path(unit['source']['path']).read_text()
 fp=ROOT/'native/openjdk/test-zero-runtime.py';ep=ROOT/'native/openjdk/prepare-source.py';bind(fp);bind(ep);fixture=load(fp,'direct_gate_fixture');extract=load(ep,'direct_gate_extract')
 oldp=ROOT/'artifacts/openjdk-zero-runtime-build.json';bind(oldp);header=Path(json.loads(oldp.read_text())['configurationHeader']['path']);bind(header)
 prelude=fixture.PRELUDE
 for constant in ('probe_heap_bytes','max_ram_policy_bytes','class_space_policy_bytes','max_metaspace_policy_bytes'):
  actual=re.search(r'^const uint64_t '+constant+r' = [^;]+;',production,re.M).group(0);prelude,n=re.subn(r'const uint64_t '+constant+r' = [^;]+;',actual,prelude);assert n==1
 prelude+='\nconst uint64_t probe_audit_bytes=128ULL*1024ULL*1024ULL;\nint direct_error,direct_calls,direct_stages;\nextern "C" int ps4java_game_heap_audit(size_t bytes){++direct_calls;assert(bytes==probe_heap_bytes);assert(zero_state.mapping.requested_bytes==probe_audit_bytes);return direct_error;}\nextern "C" void ps4java_game_heap_stage(const char*){++direct_stages;}\n'
 cases=fixture.CASES.replace('void reset() {','void reset() {\n    direct_error=direct_calls=direct_stages=0;')
 extra=r"""
 reset();assert(os::init_2()==JNI_OK && direct_calls==1 && direct_stages==2 && zero_state.mapping.requested_bytes==probe_audit_bytes);++cases;
 for(int error:{ENOMEM,EIO,EPROTO,EINVAL,EBUSY}){
  reset();direct_error=error;assert(os::init_2()==JNI_ERR && zero_state.stage==3 && startup_state.memory_code==error && zero_state.mapping_code==0 && step_count==1 && direct_calls==1 && direct_stages==2);++cases;
 }
 reset();mapping_error=ENOMEM;assert(os::init_2()==JNI_ERR && direct_calls==0 && direct_stages==0);++cases;
 reset();mutation=1;assert(os::init_2()==JNI_ERR && direct_calls==0);++cases;
 const uint64_t ram_values[]={0,256ULL<<20,1024ULL<<20,2048ULL<<20,4096ULL<<20};
 const uint64_t heap_values[]={0,128ULL<<20,256ULL<<20,512ULL<<20,1024ULL<<20,2048ULL<<20};
 for(uint64_t ram:ram_values)for(uint64_t heap:heap_values){reset();MaxRAM=ram;MaxHeapSize=heap;bool expected=ram==max_ram_policy_bytes&&heap==probe_heap_bytes;assert((os::init_2()==JNI_OK)==expected);assert(direct_calls==int(expected));if(!expected)assert(zero_state.stage==2&&zero_state.limits_code==EINVAL&&step_count==0);++cases;}
"""
 assert cases.count('    printf(')==1;cases=cases.replace('    printf(',extra+'    printf(')
 code=prelude+'\n'+'\n'.join(extract.extract_function(production,s) for s in ('void enter_zero_stage(', 'bool bounded_mapping_passed(', 'extern "C" int ps4jvm_configure_zero_runtime('))+'\n'+extract.extract_function(production,'jint os::init_2()').replace('jint os::init_2()','int os::init_2()')+'\n'+cases
 code='#include <initializer_list>\n'+code.replace('22044261',str(build['imageGateBytes'])).replace('22044260',str(build['imageGateBytes']-1))
 src=out/'actual-gate.cpp';src.write_text(code);bind(src);exe=out/'actual-gate.exe';env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 value=None
 for name,c in [('compile',[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',header.parent,'-I',ROOT/'native/openjdk','-I',ROOT/'native/libjava',src,'-o',exe]),('execute',[exe])]:
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
  if name=='execute':value=json.loads(r.stdout.strip())
 assert value['passed']>=80
 result=dict(schema=1,status='passed_actual_vm_gates_with_separate_direct_audit_failure_boundaries',build=bind(bp),checks=value['passed'],source=bind(src),executable=bind(exe),sourceBodiesExecuted=True,previousCanaryOrderingCasesRetained=True,separateAnonymousAuditMiB=128,separateDirectAuditMiB=1024,explicitHeapMiB=1024,explicitRamMiB=2048,metadataGuardsRetained=True,directFailureStopsBeforeImageAndSignals=True,nativeDependenciesInjected=True,javaExecuted=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Actual generated os::init_2/configuration/validation bodies on Windows with injected dependencies; no actual VM or Orbis syscall execution. Separate direct-core/glue references execute real host pages.')
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=value['passed'])),flush=True)
if __name__=='__main__':main()
