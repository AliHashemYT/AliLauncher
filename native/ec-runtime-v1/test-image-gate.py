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
    target=ROOT/'artifacts/ec-image-gate-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/ec-image-gate-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        r=binding(p)
        if row:assert r==row,str(p)
        inputs[r['path']]=r;return r
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);build=read('hotspot-ec-image-v1.json');old=read('hotspot-heap128-v1.json');original=read('openjdk-zero-runtime-build.json')
    assert build['changedTargetMembers']==1 and build['preservedTargetMembers']==509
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
    for name,report,expected_heap,expected_ram in [('old',old,128,256),('new',build,128,256)]:
        unit=next(u for u in report['units'] if u['member']=='zero-hotspot-primitives.o');bind(unit['source']['path'],unit['source']);production=Path(unit['source']['path']).read_text()
        prelude=fixture.PRELUDE
        for constant in ('probe_heap_bytes','max_ram_policy_bytes','class_space_policy_bytes','max_metaspace_policy_bytes'):
            actual=re.search(r'^const uint64_t '+constant+r' = [^;]+;',production,re.M).group(0)
            prelude,n=re.subn(r'const uint64_t '+constant+r' = [^;]+;',actual,prelude);assert n==1
        assert f'probe_heap_bytes = {expected_heap}ULL' in prelude and f'max_ram_policy_bytes = {expected_ram}ULL' in prelude
        cases=fixture.CASES
        extra='''
    const uint64_t ram_values[]={0,128ULL<<20,256ULL<<20,512ULL<<20};
    const uint64_t heap_values[]={0,32ULL<<20,64ULL<<20,128ULL<<20,256ULL<<20};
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
    inherited=read('heap128-policy-reference-v1.json')
    assert inherited['mappingChecks']>0 and inherited['windowsPageProtectionExecuted']
    result=dict(schema=1,status='passed_exact_ec_image_gate_bodies',build=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'),previousHeapPolicy=bind(ROOT/'artifacts/heap128-policy-reference-v1.json'),gates=gates,imageSizes=[old['imageGateBytes'],build['imageGateBytes']],mappingBodyUnchanged=True,sourceBodiesExecuted=True,nativeDependenciesInjected=True,consoleTested=False,javaExecuted=False,inputs=list(inputs.values()),commands=commands,scope='Actual old/new os::init_2 and runtime-configuration bodies retain failure/ordering and20 RAM/heap cases each, bound to each actual image size. Mapping body/archive member unchanged from previously executed canary and real-page checks. No Orbis image, EC, TLS or game execution result.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],gateChecks=sum(g['checks'] for g in gates),report=str(target))))
if __name__=='__main__':main()
