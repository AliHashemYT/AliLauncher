"""Execute the exact old/new startup predicates and bounded VM output hook."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('build166',HERE/'build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
bind=b.bind
out=Path('D:/PS4-Java-Builds/c1-policy-reference-v166')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
core=json.loads((ROOT/'artifacts/hotspot-c1-orbis-core-v5.json').read_text(encoding='utf-8'));unit=next(x for x in core['units'] if x['member']=='zero-hotspot-primitives.o');assert bind(unit['source']['path'])==unit['source']
old=Path(unit['source']['path']).read_text(encoding='utf-8');new=b.prepared_primitives(old)
session=json.loads((ROOT/'artifacts/c1-standalone-build-1.66-v1.json').read_text(encoding='utf-8'));assert Path(session['primitivesSource']['path']).read_text(encoding='utf-8')==new
def predicate(text,name):
 constants='\n'.join(re.findall(r'^const uint64_t (?:probe_heap_bytes|max_ram_policy_bytes|class_space_policy_bytes|max_metaspace_policy_bytes) =[^;]+;',text,re.M))
 expression=text.split('  zero_state.limits_code = ',1)[1].split(';',1)[0]
 return 'int '+name+'(){\n'+constants+'\nreturn '+expression+';\n}\n'
prefix=r'''
#include <assert.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
enum{Flag_CompressedClassSpaceSize_enum,Flag_MaxMetaspaceSize_enum};
#define FLAG_MEMBER_ENUM(x) Flag_##x##_enum
unsigned explicit_flags=3;
struct JVMFlag{static bool is_cmdline(int flag){return explicit_flags&(1u<<flag);}};
struct{bool max_ram_explicit,max_heap_explicit;}zero_state;
uint64_t MaxRAM,MaxHeapSize,InitialHeapSize,CompressedClassSpaceSize,MaxMetaspaceSize;
bool UseSerialGC,ReduceSignalUsage,UseNUMA,UseNUMAInterleaving,UseLargePages,MaxFDLimit,PerfAllowAtExitRegistration;
const char* AllocateHeapAt;
void reset(){MaxRAM=2048ULL<<20;MaxHeapSize=64ULL<<20;InitialHeapSize=8ULL<<20;
CompressedClassSpaceSize=16ULL<<20;MaxMetaspaceSize=128ULL<<20;zero_state={true,true};explicit_flags=3;
UseSerialGC=ReduceSignalUsage=true;UseNUMA=UseNUMAInterleaving=UseLargePages=MaxFDLimit=PerfAllowAtExitRegistration=false;AllocateHeapAt=nullptr;}
'''
cases=r'''
int main(){unsigned checks=0;reset();assert(old_policy()==EINVAL&&new_policy()==0);++checks;
reset();MaxHeapSize=1024ULL<<20;assert(old_policy()==0&&new_policy()==EINVAL);++checks;
for(int i=0;i<17;++i){reset();switch(i){
case 0:zero_state.max_ram_explicit=false;break;case 1:zero_state.max_heap_explicit=false;break;
case 2:explicit_flags=1;break;case 3:explicit_flags=2;break;
case 4:MaxRAM=128ULL<<20;break;case 5:MaxHeapSize=32ULL<<20;break;case 6:InitialHeapSize=65ULL<<20;break;
case 7:CompressedClassSpaceSize*=2;break;case 8:MaxMetaspaceSize*=2;break;case 9:UseSerialGC=false;break;
case 10:ReduceSignalUsage=false;break;case 11:UseNUMA=true;break;case 12:UseNUMAInterleaving=true;break;
case 13:UseLargePages=true;break;case 14:MaxFDLimit=true;break;case 15:PerfAllowAtExitRegistration=true;break;
case 16:AllocateHeapAt="/bad";break;}assert(new_policy()==EINVAL);++checks;}
printf("{\"exactPredicateChecks\":%u}\n",checks);}
'''
source=out/'exact_policy.cpp';source.write_text(prefix+predicate(old,'old_policy')+predicate(new,'new_policy')+cases,encoding='utf-8')
logtest=out/'output_test.cpp';logtest.write_text(r'''
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <errno.h>
#include <string>
#include <thread>
#include <vector>
extern "C" int ps4java_c1_output_open(const char*),ps4java_c1_output_close(void),ps4java_c1_vfprintf(FILE*,const char*,va_list);
extern "C" unsigned long long ps4java_c1_output_bytes(void),ps4java_c1_output_dropped(void);
int send(const char* f,...){va_list a;va_start(a,f);int n=ps4java_c1_vfprintf(nullptr,f,a);va_end(a);return n;}
int main(int argc,char** argv){assert(argc==2);unsigned checks=0;
assert(ps4java_c1_output_open("Z:/not-existing-parent/c1.log")!=0);++checks;
assert(ps4java_c1_output_open(argv[1])==0);assert(ps4java_c1_output_open(argv[1])==EBUSY);++checks;
errno=EINTR;assert(send("warning %d\n",17)==11&&errno==EINTR);++checks;
std::string large(5000,'a');assert(send("%s",large.c_str())==5000);assert(ps4java_c1_output_dropped()==1);++checks;
for(int i=0;i<100;++i)send("%s",large.c_str());assert(ps4java_c1_output_bytes()==262144);++checks;
assert(ps4java_c1_output_close()==0);assert(ps4java_c1_output_close()==EBADF);++checks;
FILE* f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);assert(ftell(f)==262144);fclose(f);++checks;
assert(ps4java_c1_output_open(argv[1])==0);std::vector<std::thread> threads;
for(int i=0;i<4;++i)threads.emplace_back([]{for(int j=0;j<2000;++j)send("bounded thread output\n");});
for(auto& t:threads)t.join();assert(ps4java_c1_output_bytes()<=262144);assert(ps4java_c1_output_close()==0);++checks;
printf("{\"outputChecks\":%u,\"bytes\":%llu,\"dropped\":%llu}\n",checks,ps4java_c1_output_bytes(),ps4java_c1_output_dropped());}
''',encoding='utf-8')
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=os.environ.copy();env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',env=env,timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
exe=out/'policy.exe';run([llvm/'clang++.exe','-std=c++17','-O2',source,'-o',exe],'compile-policy');p=json.loads(run([exe],'policy-cases'))
exe=out/'output.exe';run([llvm/'clang++.exe','-std=c++17','-O2',logtest,HERE/'vm_output.cpp','-o',exe],'compile-output');o=json.loads(run([exe,out/'vm.log'],'output-cases'))
assert p['exactPredicateChecks']==19 and o['outputChecks']==8
target=ROOT/'artifacts/c1-policy-reference-1.66-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='old_heap_refusal_reproduced_new_exact_policy_and_output_checks_passed',oldPrimitives=unit['source'],newPrimitives=session['primitivesSource'],session=bind(ROOT/'artifacts/c1-standalone-build-1.66-v1.json'),tests=[p,o],commands=commands,sources=[bind(source),bind(logtest),bind(__file__),bind(HERE/'vm_output.cpp')],consoleVmExecuted=False,gameVmChanged=False),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),policyChecks=19,outputChecks=8)))
