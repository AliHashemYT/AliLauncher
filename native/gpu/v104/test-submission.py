"""Test transparent forwarding with PC endpoints; no firmware execution."""
from pathlib import Path
from datetime import datetime, timezone
import json, subprocess, hashlib, os
HERE=Path(__file__).parent;ROOT=HERE.resolve().parents[2]
def bind(p):
    p=Path(p).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
out=Path('D:/PS4-Java-Builds/gpu-submission-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
source=out/'reference.c';source.write_text(r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>
#include <stdio.h>
static unsigned steps,submits,flushes;static int32_t returned;
static void *draw[1],*compute[1];static uint32_t size[1],cs[1];
void ps4java_gpu_trace(const char *name,int stage,int code){
 const char *expected[]={"before-sceGnmFlushGarlic","after-sceGnmFlushGarlic","before-sceGnmSubmitCommandBuffers","after-sceGnmSubmitCommandBuffers"};
 assert(stage==5 && steps<4 && !strcmp(name,expected[steps]));
 assert(code==(steps==3?returned:0));++steps;
}
void __real_sceGnmFlushGarlic(void){assert(steps==1);++flushes;}
int32_t __real_sceGnmSubmitCommandBuffers(uint32_t n,void* d[],uint32_t* s,void* c[],uint32_t* z){
 assert(steps==3 && n==1 && d==draw && s==size && c==compute && z==cs);++submits;return returned;
}
static unsigned logged;
void ps4java_gpu_driver_log(int level,const char* tag,const char* format,va_list args){char text[64];assert(level==2 && !strcmp(tag,"test"));assert(vsnprintf(text,sizeof(text),format,args)==9 && !strcmp(text,"value=123"));++logged;}
void mesa_log_v(int level,const char* tag,const char* format,va_list args){char text[64];assert(level==2 && !strcmp(tag,"test"));assert(vsnprintf(text,sizeof(text),format,args)==9 && !strcmp(text,"value=123"));++logged;}
extern void __wrap_mesa_log(int,const char*,const char*,...);
extern void __wrap_sceGnmFlushGarlic(void);
extern int32_t __wrap_sceGnmSubmitCommandBuffers(uint32_t,void*[],uint32_t*,void*[],uint32_t*);
int main(void){
 int32_t results[]={0,-1,INT32_MIN,INT32_MAX};
 for(unsigned i=0;i<4;++i){steps=0;returned=results[i];__wrap_sceGnmFlushGarlic();assert(__wrap_sceGnmSubmitCommandBuffers(1,draw,size,compute,cs)==returned);assert(steps==4);}
 __wrap_mesa_log(2,"test","value=%d",123);assert(logged==2);assert(submits==4 && flushes==4);return 0;
}
''')
llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
exe=out/'test.exe';commands=[]
for argv in [[llvm/'clang.exe','-std=gnu11','-O2',HERE/'submission.c',source,'-o',exe],[exe]]:
    p=subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True,timeout=30);assert p.returncode==0,p.stdout+p.stderr
    commands.append({'command':list(map(str,argv)),'exitCode':p.returncode})
link_path=ROOT/'artifacts/gpu-trace-link-1.04.json';link=json.loads(link_path.read_text());assert link['status']=='strict_linked_native_gpu_trace_probe'
command=next(r['command'] for r in link['commands'] if '--no-undefined' in r['command'])
assert all(command.count('--wrap='+n)==1 for n in ['sceGnmFlushGarlic','sceGnmSubmitCommandBuffers','mesa_log'])
report={'schema':1,'status':'passed_transparent_submission_forwarding_reference','cases':5,'consoleTested':False,'realDriverCalled':False,'gpuAccelerated':False,'nativePlay':False,'inputs':[bind(__file__),bind(HERE/'submission.c'),bind(source),bind(link_path)],'executable':bind(exe),'commands':commands,'scope':'Exact argument pointers/count, one real-endpoint call, event order and unchanged signed return values with injected PC endpoints. Native ELF links both wrappers; no firmware execution.'}
p=ROOT/'artifacts/gpu-submission-reference-1.04.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'cases':5,'report':str(p)}))
