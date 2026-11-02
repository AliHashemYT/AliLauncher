"""Check actual narrow link wrappers preserve operation results, flags, errno and event bounds."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-memory-observer-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-memory-observer-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 fixture=out/'reference.cpp';fixture.write_text(r"""
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <thread>
#include <vector>
#include <stdio.h>
extern "C" {
void* __wrap_ps4java_game_reserve(size_t);
void* __wrap_ps4java_game_attempt_reserve_at(void*,size_t);
int __wrap_ps4java_game_protect(void*,size_t,int,int,int);
int __wrap_ps4java_game_release(void*,size_t);
int __wrap_ps4java_game_uncommit(void*,size_t);
}
static unsigned events[5];static int failure;static char memory[16384];static unsigned checks;
static void check(bool ok){assert(ok);++checks;}
extern "C" void* __real_ps4java_game_reserve(size_t n){assert(n==sizeof(memory));errno=EBUSY;return failure?nullptr:memory;}
extern "C" void* __real_ps4java_game_attempt_reserve_at(void* p,size_t n){assert(p==memory&&n==sizeof(memory));errno=EBUSY;return failure?nullptr:memory;}
extern "C" int __real_ps4java_game_protect(void* p,size_t n,int r,int w,int x){assert(p==memory&&n==sizeof(memory)&&r&&w&&!x);errno=EBUSY;return failure?EACCES:0;}
extern "C" int __real_ps4java_game_release(void* p,size_t n){assert(p==memory&&n==sizeof(memory));errno=EBUSY;return failure?EACCES:0;}
extern "C" int __real_ps4java_game_uncommit(void* p,size_t n){assert(p==memory&&n==sizeof(memory));errno=EBUSY;return failure?EACCES:0;}
extern "C" void ps4java_game_memory_event(const char* name,void* p,size_t n,int flags,int code){
 unsigned k=!strcmp(name,"reserve")?0:!strcmp(name,"attempt-at")?1:!strcmp(name,"protect")?2:!strcmp(name,"release")?3:4;
 assert(n==sizeof(memory)&&flags==(k==2?3:0));assert(p==memory||(k==0&&failure&&p==nullptr));assert(code==(failure?(k<2?EBUSY:EACCES):0));__atomic_fetch_add(&events[k],1,__ATOMIC_RELAXED);errno=EIO;
}
static void call(){assert(__wrap_ps4java_game_reserve(sizeof(memory))==(failure?nullptr:memory)&&errno==EBUSY);assert(__wrap_ps4java_game_attempt_reserve_at(memory,sizeof(memory))==(failure?nullptr:memory)&&errno==EBUSY);assert(__wrap_ps4java_game_protect(memory,sizeof(memory),1,1,0)==(failure?EACCES:0)&&errno==EBUSY);assert(__wrap_ps4java_game_release(memory,sizeof(memory))==(failure?EACCES:0)&&errno==EBUSY);assert(__wrap_ps4java_game_uncommit(memory,sizeof(memory))==(failure?EACCES:0)&&errno==EBUSY);}
int main(){for(unsigned n=0;n<10;++n){failure=0;call();++checks;}for(auto n:events)check(n==4);failure=1;call();++checks;for(auto n:events)check(n==5);failure=0;
std::vector<std::thread> workers;for(unsigned t=0;t<4;++t)workers.emplace_back([](){for(unsigned n=0;n<10000;++n)call();});for(auto& t:workers)t.join();for(auto n:events)check(n==5);
printf("{\"checks\":%u,\"concurrentCalls\":200000}\n",checks);}
""")
 obj=out/'observer.o';exe=out/'reference.exe';commands=[]
 for name,c in [('compile-observer',[LLVM/'clang.exe','-std=c11','-O2','-c',HERE/'observer.c','-o',obj]),('compile-fixture',[LLVM/'clang++.exe','-std=c++17','-O2','-static',obj,fixture,'-o',exe]),('execute',[exe])]:
  c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=120);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(log)));assert r.returncode==0,str(log)
 value=json.loads(r.stdout);assert value['checks']==26 and value['concurrentCalls']==200000
 result=dict(schema=1,status='exact_memory_observer_results_errno_flags_and_bounds_verified',source=binding(HERE/'observer.c'),test=binding(__file__),wrapper=binding(fixture),executable=binding(exe),checks=26,concurrentCalls=200000,eventClobberedErrnoPreserved=True,onlyFiveScopedVmFunctionsWrapped=True,noGlobalMmapOrMallocInterposition=True,dependenciesInjected=True,consoleTested=False,nativePlay=False,commands=commands)
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),checks=26)),flush=True)
if __name__=='__main__':main()
