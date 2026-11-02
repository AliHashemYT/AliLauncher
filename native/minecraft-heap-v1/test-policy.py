"""Execute exact old/new VM gates and the new mapping body on real host pages."""
from datetime import datetime,timezone
from pathlib import Path
import ast,hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def main():
    target=ROOT/'artifacts/minecraft-heap-policy-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-heap-policy-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        r=binding(p)
        if row:assert r==row,str(p)
        inputs[r['path']]=r;return r
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);build=read('hotspot-minecraft-heap-v1.json');old=read('hotspot-ec-image-v1.json');original=read('openjdk-zero-runtime-build.json')
    assert build['changedTargetMembers']==2 and build['preservedTargetMembers']==508
    testpath=ROOT/'native/openjdk/test-zero-runtime.py';extractpath=ROOT/'native/openjdk/prepare-source.py';bind(testpath);bind(extractpath)
    fixture=load('heap128_previous_gate_fixtures',testpath);extract=load('heap128_exact_function_reader',extractpath)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    header=Path(original['configurationHeader']['path']);bind(header)
    for name in ('orbis_memory_audit.h','zero_runtime_config.h'):
        path=header.parent/name
        if path.is_file():bind(path)
    gates=[]
    for name,report,expected_heap,expected_ram in [('old',old,128,256),('new',build,1024,2048)]:
        unit=next(u for u in report['units'] if u['member']=='zero-hotspot-primitives.o');bind(unit['source']['path'],unit['source']);production=Path(unit['source']['path']).read_text()
        prelude=fixture.PRELUDE
        for constant in ('probe_heap_bytes','max_ram_policy_bytes','class_space_policy_bytes','max_metaspace_policy_bytes'):
            actual=re.search(r'^const uint64_t '+constant+r' = [^;]+;',production,re.M).group(0)
            prelude,n=re.subn(r'const uint64_t '+constant+r' = [^;]+;',actual,prelude);assert n==1
        assert f'probe_heap_bytes = {expected_heap}ULL' in prelude and f'max_ram_policy_bytes = {expected_ram}ULL' in prelude
        cases=fixture.CASES
        extra='''
    const uint64_t ram_values[]={0,128ULL<<20,256ULL<<20,512ULL<<20,2048ULL<<20};
    const uint64_t heap_values[]={0,32ULL<<20,64ULL<<20,128ULL<<20,256ULL<<20,1024ULL<<20};
    for (uint64_t ram:ram_values) for (uint64_t heap:heap_values) {
        reset();MaxRAM=ram;MaxHeapSize=heap;
        bool expected=ram==max_ram_policy_bytes && heap==probe_heap_bytes;
        assert((os::init_2()==JNI_OK)==expected);
        if(expected)assert(zero_state.mapping.requested_bytes==probe_heap_bytes && zero_state.mapping.bsd_flags.released);
        else assert(zero_state.stage==2 && zero_state.limits_code==EINVAL && step_count==0);
        ++cases;
    }
'''
        assert cases.count('    printf(')==1;cases=cases.replace('    printf(',extra+'    printf(')
        code=prelude+'\n'+'\n'.join(extract.extract_function(production,s) for s in ('void enter_zero_stage(', 'bool bounded_mapping_passed(', 'extern "C" int ps4jvm_configure_zero_runtime('))+'\n'+extract.extract_function(production,'jint os::init_2()').replace('jint os::init_2()','int os::init_2()')+'\n'+cases
        code=code.replace('22044261',str(report['imageGateBytes'])).replace('22044260',str(report['imageGateBytes']-1))
        source=out/(name+'-actual-gate.cpp');source.write_text(code);bind(source);exe=out/(name+'-actual-gate.exe')
        run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',header.parent,'-I',ROOT/'native/openjdk','-I',ROOT/'native/libjava',source,'-o',exe],'compile-'+name+'-gate')
        value=json.loads(run([exe],'execute-'+name+'-gate').strip());gates.append(dict(name=name,heapMiB=expected_heap,ramPolicyMiB=expected_ram,checks=value['passed'],source=bind(source),executable=bind(exe)))
    # Preserve the existing canary/failure cases and add full64/128MiB real-page checks.
    path=ROOT/'native/openjdk/test-memory-audit-reference.py';bind(path)
    raw=next(n.value for n in ast.walk(ast.parse(path.read_text())) if isinstance(n,ast.Constant) and isinstance(n.value,str) and '#include <windows.h>' in n.value)
    raw=raw.replace('!map.bsd_flags.recommit_code==false','map.bsd_flags.recommit_code==ENOSYS').replace('33U*1024U*1024U','1025U*1024U*1024U')
    extra='''
    map_mode=0;
    for (size_t large:{size_t(512U*1024U*1024U),size_t(1024U*1024U*1024U)}) {
        CHECK(ps4jvm_audit_bounded_mapping(large,&map)==0 && !active);
        CHECK(map.requested_bytes==large && map.bsd_flags.reserved_bytes==large);
        CHECK(map.bsd_flags.written_bytes==large && map.bsd_flags.verified_bytes==large);
        CHECK(map.bsd_flags.reset_verified_bytes==large && map.bsd_flags.reset_zero_passed && map.bsd_flags.released);
    }
'''
    raw=raw.replace('#include <windows.h>','#include <windows.h>\n#include <initializer_list>')
    assert raw.count('    printf(')==1;raw=raw.replace('    printf(',extra+'    printf(')
    unit=next(u for u in build['units'] if u['member']=='orbis_memory_audit.o');bind(unit['source']['path'],unit['source'])
    source=out/'mapping-reference.cpp';source.write_text(raw);bind(source);exe=out/'mapping-reference.exe';bind(ROOT/'native/openjdk/orbis_memory_audit.h')
    run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',ROOT/'native/openjdk',unit['source']['path'],source,'-o',exe],'compile-actual-mapping')
    stdout=run([exe],'execute-actual-mapping');mapping_checks=int(re.search(r'PASS: ([0-9]+)',stdout).group(1))
    result=dict(schema=1,status='passed_exact_heap_policy_gates_and_real_host_mapping',build=bind(ROOT/'artifacts/hotspot-minecraft-heap-v1.json'),gates=gates,mappingChecks=mapping_checks,mappingSizesMiB=[32,512,1024],oldRejects145FlagCombination=True,newRequiresExplicit1024Heap2048Ram=True,metadataGuardsRetainedWithExplicit128MiBMetaspace=True,gcGuardsRetained=True,sourceBodiesExecuted=True,windowsPageProtectionExecuted=True,nativeDependenciesInjected=True,consoleTested=False,javaExecuted=False,inputs=list(inputs.values()),commands=commands,scope='Exact old/new gates retain original rejection/ordering/canary tests plus30 RAM/heap pairs each. Actual mapping body exercises real Windows pages through1024MiB, failures/protection/reset/release. New128MiB metaspace is an explicit checked requirement. Host tests only; no console game result.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],gateChecks=sum(g['checks'] for g in gates),mappingChecks=mapping_checks,report=str(target))))
if __name__=='__main__':main()
