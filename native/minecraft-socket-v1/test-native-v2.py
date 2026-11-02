"""Execute the exact JNI/helper bodies and guarded production ioctl adapter."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-socket-native-reference-v2.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-socket-native-v1.json';b=json.loads(bp.read_text());assert binding(b['source']['path'])==b['source'];assert binding(b['preservedIoAdapter']['path'])==b['preservedIoAdapter']
 out=Path('D:/PS4-Java-Builds/minecraft-socket-native-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 p=ROOT/'native/openjdk/prepare-source.py';sp=importlib.util.spec_from_file_location('socket_test_extract',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);code=Path(b['source']['path']).read_text()
 body=m.extract_function(code,'Java_sun_nio_ch_Net_available(');helper=m.extract_function(code,'int NET_SocketAvailable(');assert hashlib.sha256(body.encode()).hexdigest()==b['jniBodySha256']
 fixture=out/'fixture.cpp';fixture.write_text(r'''
#include <jni.h>
#include <stdio.h>
#include <errno.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdlib.h>
#include "orbis_io.h"
#define IOS_THROWN -2
#define RESTARTABLE(cmd,result) do { do { result=(cmd); } while(result==-1 && errno==EINTR); } while(0)
static int mode,calls,retries,handled,checks;
#define CHECK(v) do {if(!(v)){fprintf(stderr,"failure line%d\n",__LINE__);abort();}++checks;}while(0)
extern "C" int socket_ref_ioctl(int fd,unsigned long request,...) {
 CHECK(fd==7);CHECK(request==0x4004667fUL);++calls;
 va_list args;va_start(args,request);int* p=va_arg(args,int*);va_end(args);
 if(retries){--retries;errno=EINTR;return -1;}
 if(mode==1){errno=EBADF;return -1;}
 if(mode==2){errno=EIO;return -1;}
 if(mode==3)return 0;
 if(mode==4){*p=-1;return 0;}
 if(mode==5){*p=9;reinterpret_cast<uint32_t*>(p)[1]=0;return 0;}
 if(mode==6){*p=9;reinterpret_cast<uint64_t*>(p)[1]=0;return 0;}
 if(mode==7){*p=9;return 1;}
 *p=mode==8?0:mode==9?2147483647:37;return 0;
}
extern "C" int sceKernelFstat(int,void*){abort();}
extern "C" int sceKernelStat(const char*,void*){abort();}
extern "C" int sceKernelUtimes(const char*,const void*){abort();}
extern "C" jint fdval(JNIEnv*,jobject){return 7;}
extern "C" jint handleSocketError(JNIEnv*,jint value){handled=value;return IOS_THROWN;}
'''+helper+'\nJNIEXPORT jint JNICALL\n'+body+r'''
int main(){
 CHECK(ps4jvm_io_pending(7,nullptr)==-1&&errno==EINVAL);
 for(mode=0;mode<=9;++mode){calls=handled=0;errno=0;int n=Java_sun_nio_ch_Net_available(nullptr,nullptr,nullptr);
  CHECK(calls==1);
  if(mode==0)CHECK(n==37&&handled==0);
  else if(mode==8)CHECK(n==0&&handled==0);
  else if(mode==9)CHECK(n==2147483647&&handled==0);
  else {CHECK(n==IOS_THROWN);CHECK(handled!=0);CHECK(handled==(mode==1?EBADF:mode==2?EIO:mode==5||mode==6?EFAULT:EPROTO));}
 }
 mode=0;calls=handled=0;retries=3;CHECK(Java_sun_nio_ch_Net_available(nullptr,nullptr,nullptr)==37);CHECK(calls==4&&handled==0&&retries==0);
 mode=1;calls=handled=0;retries=2;CHECK(Java_sun_nio_ch_Net_available(nullptr,nullptr,nullptr)==IOS_THROWN);CHECK(calls==3&&handled==EBADF&&retries==0);
 printf("SOCKET_NATIVE_PASS checks=%d\n",checks);
}
''')
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8';exe=out/'fixture.exe';commands=[]
 c=[str(llvm/'clang++.exe'),'-std=c++17','-O2','-DPS4JVM_IO_REFERENCE','-Dioctl=socket_ref_ioctl','-I',str(ROOT/'native/libjava'),'-I',str(jdk/'include'),'-I',str(jdk/'include/win32'),str(fixture),str(ROOT/'native/libjava/orbis_io.cpp'),'-o',str(exe)]
 env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 for n,c in [('compile',c),('execute',[str(exe)])]:
  r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=120);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(log)));assert r.returncode==0,str(log)
 import re
 checks=int(re.search(r'SOCKET_NATIVE_PASS checks=(\d+)',r.stdout)[1]);assert checks>=80
 result=dict(schema=1,status='exact_available_body_and_guarded_ioctl_reference_passed',build=binding(bp),checks=checks,productionIoAdapter=b['preservedIoAdapter'],exactJniBodySha256=b['jniBodySha256'],test=binding(__file__),fixture=binding(fixture),commands=commands,outputDirectory=str(out),osAndJniBoundaryInjected=True,consoleTested=False,nativePlay=False,scope='Exact pinned available/helper statements, unchanged production guarded BSD ioctl adapter. Covers empty/positive/INT_MAX, repeated EINTR then success/failure, EBADF/EIO, unwritten/negative/nonzero ioctl responses and both canary overwrites. This is not a live socket or PS4 result.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=checks)))
if __name__=='__main__':main()
