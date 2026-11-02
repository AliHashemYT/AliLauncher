"""Test production built-in JNI registry and verify real target address aliases."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=root/'build/openjdk-builtin-java-reference')
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
source = root / 'native/openjdk/orbis_builtin_java.cpp'
header = source.with_suffix('.h')
fixture = out / 'reference.cpp'
fixture.write_text(r'''
#include "orbis_builtin_java.h"
#include <atomic>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <string>
#include <thread>
#include <vector>
static unsigned checks = 0;
static void fixture_onload() { }
static void fixture_a() { }
static void fixture_z() { }
static const Ps4jvmBuiltinSymbol valid[] = {
    {"JNI_OnLoad_java",fixture_onload},{"Java_A",fixture_a},{"Java_Z",fixture_z}
};
static const Ps4jvmBuiltinSymbol alternate[] = {
    {"JNI_OnLoad_java",fixture_onload},{"Java_A",fixture_a},{"Java_Z",fixture_z}
};
#define CHECK(v) do {++checks;if(!(v)){printf("FAIL line %d\n",__LINE__);return 1;}}while(0)
int main(int argc,char** argv) {
    if(argc!=2) return 2;
    const char* which=argv[1];
    CHECK(ps4jvm_builtin_java_handle()==nullptr);
    void* output=(void*)UINTPTR_MAX;
    CHECK(ps4jvm_builtin_java_lookup(nullptr,"Java_A",&output)==EINVAL && output==nullptr);
    int expected=EINVAL, invalid_result=0;
    bool invalid_case=true;
    char long_name[513];memset(long_name,'a',sizeof(long_name));memcpy(long_name,"Java_",5);long_name[512]=0;
    Ps4jvmBuiltinSymbol malformed[3]={{"JNI_OnLoad_java",fixture_onload},{"Java_A",fixture_a},{"Java_Z",fixture_z}};
    if(!strcmp(which,"null_table")) invalid_result=ps4jvm_register_builtin_java(nullptr,1);
    else if(!strcmp(which,"zero_count")) invalid_result=ps4jvm_register_builtin_java(valid,0);
    else if(!strcmp(which,"oversized_count")) invalid_result=ps4jvm_register_builtin_java(valid,4097);
    else if(!strcmp(which,"empty_name")) {
        malformed[1].name="";invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"null_name")) {
        malformed[1].name=nullptr;invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"null_function")) {
        malformed[1].function=nullptr;invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"bad_prefix")) {
        malformed[1].name="JVM_GetVersionInfo";invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"wrong_onload")) {
        malformed[0].name="JNI_OnLoad";invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"unsorted")) {
        malformed[0]=valid[1];malformed[1]=valid[0];invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"duplicate")) {
        malformed[2].name="Java_A";invalid_result=ps4jvm_register_builtin_java(malformed,3);
    } else if(!strcmp(which,"long_name")) {
        malformed[1].name=long_name;invalid_result=ps4jvm_register_builtin_java(malformed,2);
    } else if(!strcmp(which,"missing_onload")) {
        expected=ENOENT;invalid_result=ps4jvm_register_builtin_java(valid+1,2);
    } else invalid_case=false;
    if(invalid_case) {
        CHECK(invalid_result==expected);
        CHECK(ps4jvm_builtin_java_handle()==nullptr);
        CHECK(ps4jvm_register_builtin_java(valid,3)==0);
        CHECK(ps4jvm_builtin_java_handle()!=nullptr);
    } else if(!strcmp(which,"minimum_table")) {
        static const Ps4jvmBuiltinSymbol minimum[]={{"JNI_OnLoad_java",fixture_onload}};
        CHECK(ps4jvm_register_builtin_java(minimum,1)==0);
        output=(void*)UINTPTR_MAX;
        CHECK(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),"JNI_OnLoad_java",&output)==0 && output==(void*)fixture_onload);
    } else if(!strcmp(which,"maximum_table")) {
        std::vector<std::string> names;names.reserve(4096);names.emplace_back("JNI_OnLoad_java");
        for(unsigned i=0;i<4095;++i){char name[32];sprintf(name,"Java_%04u",i);names.emplace_back(name);}
        std::vector<Ps4jvmBuiltinSymbol> table;table.reserve(4096);
        for(const auto& name:names)table.push_back({name.c_str(),fixture_a});
        CHECK(ps4jvm_register_builtin_java(table.data(),table.size())==0);
        CHECK(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),"Java_4094",&output)==0 && output==(void*)fixture_a);
    } else if(!strcmp(which,"longest_valid_name")) {
        long_name[511]=0;malformed[1].name=long_name;
        CHECK(ps4jvm_register_builtin_java(malformed,2)==0);
        CHECK(ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),long_name,&output)==0 && output==(void*)fixture_a);
    } else {
        CHECK(ps4jvm_register_builtin_java(valid,3)==0);
        void* handle=ps4jvm_builtin_java_handle();CHECK(handle!=nullptr);
        if(!strcmp(which,"idempotent")) {
            CHECK(ps4jvm_register_builtin_java(valid,3)==0);
            CHECK(ps4jvm_register_builtin_java(valid,3)==0 && ps4jvm_builtin_java_handle()==handle);
        } else if(!strcmp(which,"new_table_busy")) {
            CHECK(ps4jvm_register_builtin_java(alternate,3)==EBUSY);
            CHECK(ps4jvm_register_builtin_java(valid,2)==EBUSY);
            CHECK(ps4jvm_builtin_java_handle()==handle);
        } else if(!strcmp(which,"exact_handles")) {
            for(void* wrong:{(void*)nullptr,(void*)1,(void*)fixture_a,(void*)(uintptr_t(handle)+1)}) {
                output=(void*)UINTPTR_MAX;
                CHECK(ps4jvm_builtin_java_lookup(wrong,"Java_A",&output)==EINVAL && output==nullptr);
            }
            CHECK(ps4jvm_builtin_java_lookup(handle,"Java_A",&output)==0 && output==(void*)fixture_a);
        } else if(!strcmp(which,"all_functions")) {
            for(const auto& symbol:valid) {
                CHECK(ps4jvm_builtin_java_lookup(handle,symbol.name,&output)==0 && output==(void*)symbol.function);
            }
        } else if(!strcmp(which,"unknown_names")) {
            for(const char* name:{"Java_0","Java_B","Java_zz","JNI_OnLoad","java_A","JVM_GetVersionInfo"}) {
                output=(void*)UINTPTR_MAX;
                CHECK(ps4jvm_builtin_java_lookup(handle,name,&output)==ENOENT && output==nullptr);
            }
        } else if(!strcmp(which,"invalid_lookup")) {
            CHECK(ps4jvm_builtin_java_lookup(handle,"Java_A",nullptr)==EINVAL);
            for(const char* name:{(const char*)nullptr,"",(const char*)long_name}) {
                output=(void*)UINTPTR_MAX;
                CHECK(ps4jvm_builtin_java_lookup(handle,name,&output)==EINVAL && output==nullptr);
            }
        } else if(!strcmp(which,"reader_threads")) {
            std::atomic<unsigned> failures{0};std::vector<std::thread> readers;
            for(unsigned reader=0;reader<8;++reader)readers.emplace_back([&]{
                for(unsigned iteration=0;iteration<5000;++iteration) {
                    for(const auto& symbol:valid) {
                        void* address=(void*)UINTPTR_MAX;
                        if(ps4jvm_builtin_java_handle()!=handle || ps4jvm_builtin_java_lookup(handle,symbol.name,&address) ||
                           address!=(void*)symbol.function)++failures;
                    }
                    void* address=(void*)UINTPTR_MAX;
                    if(ps4jvm_builtin_java_lookup(handle,"Java_Unknown",&address)!=ENOENT || address)++failures;
                }
            });
            for(auto& reader:readers)reader.join();
            CHECK(failures.load()==0 && ps4jvm_builtin_java_handle()==handle);
            printf("Concurrent readers: 160000 lookups, 0 failures\n");
        } else return 3;
    }
    printf("PASS %s: %u checks; fresh process; no JNI functions invoked\n",which,checks);
}
''')
exe = out/'reference.exe'
command = [str(llvm/'clang++.exe'),'-std=c++17','-O2','-static','-pthread','-I',str(source.parent),
           str(source),str(fixture),'-o',str(exe)]
compiled = subprocess.run(command,capture_output=True,text=True)
(out/'compile.log').write_text(compiled.stdout+compiled.stderr)
if compiled.returncode: raise SystemExit('Registry reference compilation failed: '+str(out/'compile.log'))
cases = ['null_table','zero_count','oversized_count','empty_name','null_name','null_function','bad_prefix',
         'wrong_onload','unsorted','duplicate','long_name','missing_onload','minimum_table','maximum_table',
         'longest_valid_name','idempotent','new_table_busy','exact_handles','all_functions','unknown_names',
         'invalid_lookup','reader_threads']
results=[]
for case in cases:
    result = subprocess.run([str(exe),case],check=True,capture_output=True,text=True,timeout=20)
    match = re.search(r'PASS '+re.escape(case)+r': (\d+) checks',result.stdout)
    if not match: raise ValueError('Missing fresh-process case result: '+case)
    results.append({'case':case,'checks':int(match.group(1)),'output':result.stdout.strip()})

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
build_path = root/'artifacts/openjdk-builtin-java-build.json'
build = json.loads(build_path.read_text())
archive, table_source, table_object = (Path(build[key]) for key in ('archive','source','object'))
for key,path in (('archive',archive),('source',table_source),('object',table_object)):
    if sha(path)!=build[key+'Sha256']: raise ValueError('Target built-in input changed: '+key)
symbols = build['symbols']
if build['symbolCount']!=216 or len(symbols)!=216 or symbols!=sorted(set(symbols)) or symbols[0]!='JNI_OnLoad_java':
    raise ValueError('Expected the current complete sorted 216-entry target table')
table_text = table_source.read_text()
aliases = re.findall(r'extern "C" void builtin_symbol_(\d+)\(void\) __asm__\("([^"]+)"\);',table_text)
entries = re.findall(r'\{"([^"]+)", &builtin_symbol_(\d+)\}',table_text)
if aliases!=[(str(i),name) for i,name in enumerate(symbols)] or entries!=[(name,str(i)) for i,name in enumerate(symbols)]:
    raise ValueError('Target table aliases do not exactly address recorded JNI symbols')
wrapper=re.search(r'extern "C" int ps4jvm_register_compiled_java\(\)\s*\{([^}]+)\}',table_text)
if not wrapper or re.sub(r'\s+','',wrapper.group(1))!='returnps4jvm_register_builtin_java(table,sizeof(table)/sizeof(table[0]));':
    raise ValueError('Generated wrapper must only register addresses; it cannot call wrong-signature aliases')
def nm(path,defined=False):
    args=[str(llvm/'llvm-nm.exe'),'--format=posix']
    if defined: args.append('--defined-only')
    return subprocess.run(args+[str(path)],check=True,capture_output=True,text=True).stdout
archive_defs={}
for line in nm(archive,True).splitlines():
    match=re.fullmatch(r'(\S+) ([A-Za-z?]) ([0-9a-fA-F]+)(?: ([0-9a-fA-F]+))?',line)
    if match: archive_defs.setdefault(match.group(1),[]).append(match.group(2))
for name in symbols:
    if name not in archive_defs or not any(kind in ('T','W') for kind in archive_defs[name]):
        raise ValueError('Table symbol has no real target function definition: '+name)
object_symbols={}
for line in nm(table_object).splitlines():
    match=re.fullmatch(r'(\S+) ([A-Za-z?]) ([0-9a-fA-F]+)(?: ([0-9a-fA-F]+))?',line)
    if match: object_symbols[match.group(1)]=match.group(2)
undefined={name for name,kind in object_symbols.items() if kind=='U'}
if undefined!=set(symbols)|{'ps4jvm_register_builtin_java'}:
    raise ValueError('Table object must import each actual JNI address and only the registry API')
defined_functions={name for name,kind in object_symbols.items() if kind in ('T','W')}
if defined_functions!={'ps4jvm_register_compiled_java'}:
    raise ValueError('The generated table unexpectedly contains JNI implementations')
embedded=json.loads((root/'artifacts/libjava-embedded-build.json').read_text())
if not embedded.get('staticNative') or embedded['compiledUnits']!=embedded['selectedUnits'] or \
   set(embedded['jniExports'])!=set(symbols)-{'JNI_OnLoad_java'} or sha(archive)!=embedded['archiveSha256']:
    raise ValueError('Recorded table does not match the actual STATIC_BUILD class-library export set')
report={'schema':1,'status':'passed','cases':len(results),'checks':sum(r['checks'] for r in results),
    'source':str(source),'sourceSha256':sha(source),'header':str(header),'headerSha256':sha(header),
    'command':command,'results':results,'concurrentReaderLookups':160000,
    'targetBindings':{'status':'passed','symbolCount':216,'sourceArtifact':str(build_path),
        'sourceArtifactSha256':sha(build_path),'archiveSha256':sha(archive),
        'tableSourceSha256':sha(table_source),'tableObjectSha256':sha(table_object),
        'realFunctionDefinitions':216,'tableDefinedFunctions':sorted(defined_functions),
        'scope':'Target archive/object address binding and function definitions; no target JNI implementations executed'},
    'consoleTested':False,'javaExecuted':False,'jniExecuted':False,
    'scope':'Actual production registry, fresh process for every case, no production reset API or mock target JNI implementations'}
(root/'artifacts/openjdk-builtin-java-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(f"PASS: {len(results)} fresh-process registry cases, {report['checks']} checks; 160000 concurrent-reader lookups")
print('PASS: all 216 table aliases import real target JNI/OnLoad definitions; table contains no fabricated JNI functions')
