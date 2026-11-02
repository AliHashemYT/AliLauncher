"""PC injected failures for the exact native pre-JNI semaphore preflight body."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'native/openjdk/zero_bootstrap_probe.cpp'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
spec = importlib.util.spec_from_file_location('preflight_extract', ROOT / 'native/openjdk/prepare-source.py')
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)
body = overlay.extract_function(SOURCE.read_text(), 'int semaphore_preflight()')
text = SOURCE.read_text()
assert text.index('r->configuration_code=semaphore_preflight();') < text.index('r->create_code=JNI_CreateJavaVM(')
assert 'if(r->configuration_code)return r->code=r->configuration_code;' in text
inputs = [SOURCE, Path(__file__), ROOT / 'native/openjdk/prepare-source.py']
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
before = {str(p): digest(p) for p in inputs}
fixture = r'''
#include <stdint.h>
#include <errno.h>
#include <time.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
struct sem_t {unsigned char bytes[32];};
int mode=0, tokens=0, creates=0, destroys=0, timed=0, marks=0;
bool initialized=false;
const char* labels[24]={};
void mark(const char* name){labels[marks++]=name;}
int native_error(){return errno>0?errno:EIO;}
int fail(int error){errno=error;return -1;}
int ps4jvm_orbis_sem_init(sem_t* value,int,unsigned count){
 ++creates;
 if(mode==1 || (mode==10&&creates==2))return fail(ENOSPC);
 initialized=true;tokens=count;
 if(mode==2)reinterpret_cast<unsigned char*>(value)[-1]^=1;
 return 0;
}
int ps4jvm_orbis_sem_destroy(sem_t*){
 ++destroys;if(mode==9||(mode==12&&destroys==2))return fail(EIO);
 initialized=false;return 0;
}
int ps4jvm_orbis_sem_post(sem_t*){if(mode==4)return fail(EIO);++tokens;return 0;}
int ps4jvm_orbis_sem_trywait(sem_t*){
 if(mode==3&&tokens==0)return 0;
 if(tokens==0)return fail(EAGAIN);
 --tokens;return 0;
}
int ps4jvm_orbis_sem_wait(sem_t*){
 if(mode==5||(mode==11&&creates==2))return fail(EINTR);
 return ps4jvm_orbis_sem_trywait(nullptr);
}
int ps4jvm_clock_gettime(int,timespec* t){if(mode==6)return fail(EIO);t->tv_sec=1700000000;t->tv_nsec=999000000;return 0;}
int ps4jvm_orbis_sem_timedwait(sem_t*,const timespec* t){
 ++timed;if(t->tv_nsec!=1000000||t->tv_sec!=1700000001)return fail(EINVAL);
 if(mode==7&&timed==1)return 0;
 if(mode==8&&timed==2)return fail(EAGAIN);
 if(tokens){--tokens;return 0;}return fail(ETIMEDOUT);
}
'''+body+r'''
int main(int argc,char**argv){
 if(argc!=2)return 1;mode=atoi(argv[1]);int result=semaphore_preflight();
 const int expected[]={0,ENOSPC,EPROTO,EPROTO,EIO,EINTR,EIO,EPROTO,EAGAIN,EIO,ENOSPC,EINTR,EIO};
 if(mode<0||mode>12||result!=expected[mode])return 2;
 if(mode!=1&&destroys==0)return 3;
 if(mode==2&&destroys!=1)return 4;
 if(mode!=0&&strcmp(labels[marks-1],"Zero native semaphore preflight failed"))return 5;
 if(mode==0){
   if(creates!=2||destroys!=2||tokens||initialized||marks!=10||strcmp(labels[marks-1],"Zero native semaphore preflight passed"))return 6;
   for(int i=1;i<=8;++i){char needle[48];snprintf(needle,sizeof(needle),"Zero native semaphore case %d ",i);if(strncmp(labels[i],needle,strlen(needle)))return 7;}
 }
 printf("%d %d %d %d\n",mode,result,creates,destroys);
}
'''
with tempfile.TemporaryDirectory(prefix='zero-semaphore-preflight-', dir='D:/PS4-Java-Builds') as temporary:
    out=Path(temporary);cpp=out/'preflight.cpp';exe=out/'preflight.exe'
    cpp.write_text(fixture)
    subprocess.run([str(LLVM/'clang++.exe'),'-std=c++17','-O1','-Wall','-Wextra','-Werror',str(cpp),'-o',str(exe)],check=True,capture_output=True)
    cases=[]
    for mode in range(13):
        run=subprocess.run([str(exe),str(mode)],check=True,capture_output=True,text=True)
        cases.append({'mode':mode,'status':'passed','observed':run.stdout.strip()})
assert before=={str(p):digest(p) for p in inputs}, 'Preflight input changed during testing'
receipt={'schema':1,'status':'passed','scope':'Exact preflight body with injected calls/errors; no native syscalls, console, JVM or Java execution',
         'cases':cases,'completedCases':13,'preJniFailureGateVerified':True,'successCaseMarkers':8,
         'inputs':[{'path':str(p),'sha256':before[str(p)]} for p in inputs]}
(ROOT/'artifacts/openjdk-zero-semaphore-preflight-reference.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS: 13 pre-JNI semaphore preflight cases (PC injected scope)')
