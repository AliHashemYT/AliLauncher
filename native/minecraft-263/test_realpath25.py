"""Run the real resolver and Java25 canonicalizer with supplied PC OS boundaries."""
from common import *
import importlib.util,re
out=output('java25-realpath-reference');commands=[]
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
fixtureModule=module('existing_realpath_tests',ROOT/'native/openjdk/test-zero-realpath.py')
helpers=module('port_helpers',ROOT/'native/openjdk/prepare-source.py')
vm=json.loads((ROOT/'artifacts/java25-bootstrap-link-v3.json').read_text(encoding='utf8'))
support=json.loads((ROOT/'artifacts/java25-bootstrap-support-v2.json').read_text(encoding='utf8'))
backend=vm['realpathAdapter']['source'];assert bind(backend['path'])==backend
primitive=next(x for x in vm['commands'] if Path(x.get('source',{}).get('path','')).name=='java25-hotspot-primitives.cpp')
recorder=helpers.extract_function(Path(primitive['source']['path']).read_text(encoding='utf8'),'extern "C" void ps4jvm_zero_record_canonicalizer(')
include=out/'include';(include/'orbis').mkdir(parents=True)
types=(SDK/'include/orbis/_types/kernel.h').read_text(encoding='utf8')
selected='\n'.join(re.search(r'typedef struct '+name+r'\s*\{.*?\}\s*'+name+r';',types,re.S).group(0)
    for name in ['OrbisKernelModuleSegmentInfo','OrbisKernelModuleInfo'])
selected+='\n'+re.search(r'typedef uint32_t OrbisKernelModule;',types).group(0)
declarations=(SDK/'include/orbis/libkernel.h').read_text(encoding='utf8')
selected+='\nextern "C" {\n'+'\n'.join(re.search(r'int32_t '+name+r'\([^;]+;',declarations).group(0)
    for name in ['sceKernelDlsym','sceKernelGetModuleInfo','sceKernelGetModuleList'])+'\n}\n'
(include/'orbis/libkernel.h').write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\n'+selected,encoding='utf8')
(include/'zero_runtime_config.h').write_text('#pragma once\n#include <stdint.h>\n#include <stddef.h>\nextern "C" {\nvoid ps4jvm_zero_record_vm_phase(unsigned);\nvoid ps4jvm_zero_record_canonicalizer(int,int,uint64_t,unsigned,int,int);\n}\n',encoding='utf8')
fixture=fixtureModule.FIXTURE.replace('@RECORDER@',recorder)
fixture='extern "C" int JDK_Canonicalize(const char*,char*,int);\n'+fixture
assert fixture.count('CHECK(native_errno_value == 123);')==1
fixture=fixture.replace('CHECK(native_errno_value == 123);',
    'if(strncmp(active_case,"Java25_upstream_",16)) CHECK(native_errno_value == 123);',1)
anchor='    printf("{\\"passed\\":%u,';assert fixture.count(anchor)==1
more='''
    active_case="Java25_upstream_canonicalizer_success";
    scenario={};native_errno_value=123;zero_state={};phases.clear();native_calls=0;
    memset(output,0x5a,sizeof(output));errno=0;
    CHECK(JDK_Canonicalize("/app0/runtime/lib/modules",output,4096)==0);
    CHECK(!strcmp(output,"/app0/runtime/lib/modules") && output[4096]==0x5a && native_calls==1);
    passed_names.emplace_back(active_case);++passed;++success_count;++native_case_count;
    active_case="Java25_upstream_canonicalizer_native_failure";
    scenario={};scenario.native=Native::null_zero;native_errno_value=123;zero_state={};phases.clear();native_calls=0;errno=0;
    CHECK(JDK_Canonicalize("/app0/runtime/lib/modules",output,4096)==-1 && errno==ENOSYS && native_calls==2);
    passed_names.emplace_back(active_case);++passed;++native_case_count;
    active_case="Java25_upstream_canonicalizer_short_buffer";
    scenario={};native_calls=0;errno=0;
    CHECK(JDK_Canonicalize("/app0/runtime/lib/modules",output,128)==-1 && errno==EINVAL && native_calls==0);
    passed_names.emplace_back(active_case);++passed;
'''
fixture=fixture.replace(anchor,more+anchor,1)
f=out/'fixture.cpp';f.write_text(fixture,encoding='utf8')
def checked(c,label):
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
adapter=out/'realpath.o'
checked([LLVM/'clang++.exe','-std=c++17','-O2','-Wall','-Wextra','-Werror','-I',include,
    '-DPS4JVM_ZERO_RUNTIME_CONFIG_H','-include',include/'zero_runtime_config.h','-c',backend['path'],'-o',adapter],'compile-exact-Orbis-resolver')
# Preserve the actual production canonicalizer body. Only suppress unused JNI
# declarations for this host C-only boundary test and use the target path limit.
limits=include/'host_path_limits.h';limits.write_text('#include <limits.h>\n#undef PATH_MAX\n#define PATH_MAX 4096\nchar* ps4jvm_zero_native_realpath(const char*,char*);\n',encoding='utf8')
canonical=next(x for x in support['units'] if Path(x['source']['path']).name=='canonicalize_md.c');assert bind(canonical['source']['path'])==canonical['source']
objects=[]
for source in [Path(canonical['source']['path']),SOURCE/'src/java.base/unix/native/libjava/path_util.c']:
    obj=out/(source.stem+'.o');checked([LLVM/'clang.exe','-std=c11','-O2','-DJDK_UTIL_H','-DJNIEXPORT=','-D_ALLBSD_SOURCE=1','-Dalloca=__builtin_alloca',
        '-I',SOURCE/'src/java.base/share/native/libjava','-I',SOURCE/'src/java.base/unix/native/libjava','-include',limits,'-c',source,'-o',obj],source.stem);objects.append(obj)
exe=out/'realpath25.exe';checked([LLVM/'clang++.exe','-std=c++17','-O2','-Wall','-Wextra','-Werror','-static','-I',include,f,adapter,*objects,'-o',exe],'link-real-canonicalizer-fixture')
result=json.loads(checked([exe],'execute-resolver-and-upstream-canonicalizer'))
assert all(x in result['caseNames'] for x in ['Java25_upstream_canonicalizer_success','Java25_upstream_canonicalizer_native_failure','Java25_upstream_canonicalizer_short_buffer'])
undefined=checked([LLVM/'llvm-nm.exe','-u',support['canonicalizer']['path']],'audit-target-canonicalizer-relocations')
assert re.search(r'\bU ps4jvm_zero_native_realpath$',undefined,re.M) and not re.search(r'\bU realpath$',undefined,re.M)
report('java25-realpath-reference-v1.json',dict(schema=1,status='PC_supplied_native_boundaries_passed_not_console_execution',
    commands=commands,outputDirectory=str(out),result=result,productionResolver=backend,productionCanonicalizer=canonical['source'],
    targetCanonicalizerCallsScopedOrbisResolver=True,existingAlgorithmPreserved=True,nativeBoundariesSupplied=True,
    nativePs4SyscallsExecuted=False,java25VmExecuted=False,consoleTested=False))
