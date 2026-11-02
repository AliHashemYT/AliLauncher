"""Exercise the exact bootstrap file reader with malformed bytes and I/O failures."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
unit=ROOT/'native/openjdk/zero_bootstrap_probe.cpp'
text=unit.read_text()
reader=text[text.index('int native_error()'):text.index('bool exception(')]
clang=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
payload=bytes(range(19))
digest=hashlib.sha256(payload).hexdigest()
with tempfile.TemporaryDirectory(prefix='zero-probe-files-',dir='D:/PS4-Java-Builds') as temporary:
    out=Path(temporary)
    source=out/'reader.cpp'
    source.write_text(r'''
#include "probe_sha256.h"
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int mode=0,calls=0;
static ssize_t checked_read(int fd,void* p,size_t n) {
  if(mode==1&&calls++==0){errno=EINTR;return -1;}
  if(mode==2){errno=EIO;return -1;}
  return read(fd,p,n>3?3:n);
}
static int checked_close(int fd) {
  int code=close(fd);if(mode==3){errno=EIO;return -1;}return code;
}
#define read checked_read
#define close checked_close
'''+reader+r'''
int main(int argc,char** argv) {
  if(argc==2){printf("%d %d %d %d\n",EPROTO,EINVAL,ENOENT,EIO);return 0;}
  if(argc!=7)return 1;
  mode=atoi(argv[5]);
  struct {unsigned char pre[8],data[19],post[8];} guarded;
  memset(&guarded,0xa5,sizeof(guarded));
  uint64_t bytes=0;char hex[65]={};
  int code=check_file(argv[1],strtoull(argv[2],nullptr,10),argv[3],&bytes,hex,guarded.data,atoi(argv[4]));
  for(int i=0;i<8;++i)if(guarded.pre[i]!=0xa5||guarded.post[i]!=0xa5)return 2;
  if(atoi(argv[6]))for(int i=0;i<19;++i)if(guarded.data[i]!=i)return 3;
  printf("%d %llu %s\n",code,(unsigned long long)bytes,hex);
}
''')
    exe=out/'reader.exe'
    subprocess.run([str(clang),'-std=c++17','-O2','-I',str(ROOT/'native/openjdk'),str(source),'-o',str(exe)],check=True,capture_output=True)
    protocol,invalid,missing,io=map(int,subprocess.run([str(exe),'errno'],check=True,capture_output=True,text=True).stdout.split())
    file=out/'probe.class'
    cases=[]
    def check(name,data,expected_bytes=19,expected_hash=digest,capacity=19,mode=0,code=0,copy=False,path=None):
        file.write_bytes(data)
        result=subprocess.run([str(exe),str(path or file),str(expected_bytes),expected_hash,str(capacity),str(mode),str(int(copy))],check=True,capture_output=True,text=True)
        observed=int(result.stdout.split()[0]);assert observed==code,(name,observed,code)
        if code==0:
            assert result.stdout.split()[1:]==[str(expected_bytes),expected_hash],name
        cases.append(name)
    check('actual bytes copied with intact canaries',payload,copy=True)
    check('EINTR retry and short reads',payload,mode=1,copy=True)
    check('truncated file rejected',payload[:-1],code=protocol)
    check('appended bytes rejected',payload+b'x',code=protocol)
    check('altered byte rejected',b'x'+payload[1:],code=protocol)
    check('wrong expected digest rejected',payload,expected_hash='0'*64,code=protocol)
    check('destination too short rejected before read',payload,capacity=18,code=invalid)
    check('missing file rejected',payload,path=out/'absent.class',code=missing)
    check('read failure retained',payload,mode=2,code=io)
    check('close failure retained',payload,mode=3,code=io,copy=True)
    check('empty file hash',b'',expected_bytes=0,expected_hash=hashlib.sha256(b'').hexdigest())
report={'schema':1,'status':'passed','cases':cases,'source':str(unit),
        'sourceSha256':hashlib.sha256(unit.read_bytes()).hexdigest(),
        'scope':'Actual bootstrap reader body, independent SHA oracle, guarded destination and injected I/O failures; PC only'}
(ROOT/'artifacts/openjdk-zero-probe-files-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'passed','cases':len(cases)}))
