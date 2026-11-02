"""Real full-file SHA checks and injected I/O failures in the production helper."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/minecraft-entry-native-hash-reference-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-entry-native-hash-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    source=out/'check.cpp';source.write_text(r'''#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
static int mode=0,opens=0,closes=0;
static FILE* real_open(const char* p,const char* m){++opens;return fopen(p,m);}
static size_t fake_read(void* p,size_t a,size_t n,FILE* f){if(mode==1){errno=EIO;return 0;}return fread(p,a,n,f);}
static int fake_error(FILE* f){return mode==1?1:ferror(f);}
static int fake_close(FILE* f){++closes;int r=fclose(f);if(mode==2){errno=EIO;return EOF;}return r;}
#define fopen real_open
#define fread fake_read
#define ferror fake_error
#define fclose fake_close
#include "file_hash.hpp"
int main(int argc,char** argv){if(argc!=6)return 2;mode=atoi(argv[4]);uint64_t observed=999;
int code=ps4java_entry_file_hash(atoi(argv[5])==1?nullptr:argv[1],strtoull(argv[2],nullptr,10),atoi(argv[5])==2?nullptr:argv[3],atoi(argv[5])==3?nullptr:&observed);
printf("%d %llu %d %d\n",code,(unsigned long long)observed,opens,closes);}
''')
    clang=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe';exe=out/'hash-check.exe'
    c=[str(clang),'-std=c++17','-O2','-I',str(HERE),'-I',str(ROOT/'native/openjdk'),str(source),'-o',str(exe)];p=subprocess.run(c,capture_output=True,text=True);assert p.returncode==0,p.stderr
    cases=[]
    def check(name,path,count,sha,mode=0,null=0,success=True,actual=None,opened=1):
        p=subprocess.run([str(exe),str(path),str(count),sha,str(mode),str(null)],capture_output=True,text=True,check=True);code,n,opens,closes=map(int,p.stdout.split());assert (code==0)==success,name;assert opens==opened and closes==(0 if name=='absent' or not opened else 1),name
        if actual is not None:assert n==actual,(name,n)
        cases.append(dict(name=name,code=code,bytes=n,opens=opens,closes=closes))
    for n in [0,1,55,56,57,63,64,65,16383,16384,16385,1048577]:
        path=out/('input-'+str(n));data=bytes((i*137+23)&255 for i in range(n));path.write_bytes(data);check('size-'+str(n),path,n,hashlib.sha256(data).hexdigest(),actual=n)
    ref=json.loads((ROOT/'artifacts/minecraft-entry-probe-reference-v1.json').read_text());client=Path(ref['officialClient']['path']);assert binding(client)==ref['officialClient'];sha=ref['officialClient']['sha256'];n=ref['officialClient']['bytes']
    check('actual-client',client,n,sha,actual=n)
    check('wrong-sha',client,n,'0'*64,success=False,actual=n)
    check('too-short',client,n+1,sha,success=False,actual=n)
    check('too-long',client,n-1,sha,success=False)
    check('read-error',client,n,sha,mode=1,success=False,actual=0)
    check('close-error',client,n,sha,mode=2,success=False,actual=n)
    check('absent',out/'absent',n,sha,success=False,actual=0)
    for k in [1,2,3]:check('null-'+str(k),client,n,sha,null=k,success=False,opened=0)
    check('malformed-digest',client,n,'short',success=False,opened=0)
    result=dict(schema=1,status='passed_production_native_file_hash_and_io_failure_cases',consoleTested=False,checks=len(cases),cases=cases,productionBodyExecuted=True,independentHashlibComparison=True,actualClientHashed=True,inputs=[binding(__file__),binding(HERE/'file_hash.hpp'),binding(ROOT/'native/openjdk/probe_sha256.h'),binding(source),binding(clang),binding(exe),ref['officialClient']],scope='Windows full native SHA file paths, padding/read-buffer boundaries, pinned client, mismatch/truncation/read/close/null failures; no Orbis execution result.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],checks=len(cases),report=str(target))))
if __name__=='__main__':main()
