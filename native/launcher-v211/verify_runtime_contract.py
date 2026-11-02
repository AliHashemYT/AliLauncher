"""Exercise the exact old/new native image validator bodies against bounded host IO doubles."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,subprocess
out=Path('G:/OrbisCraft-Builds/runtime-contract-reference-2.11')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
report=json.loads((ROOT/'artifacts/runtime-image-contract-2.11-v2.json').read_text())
spec=importlib.util.spec_from_file_location('extract_runtime_functions',ROOT/'native/openjdk/prepare-source.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
prefix=r'''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <vector>
#include <cassert>
#include <unistd.h>
#undef EPROTO
#define EPROTO 92
#define PROT_READ 1
#define O_RDONLY 0
#define MAP_FAILED ((void*)-1)
struct Ps4jvmIoStat{uint32_t st_mode;int64_t st_size;};
static std::vector<unsigned char> image;
static int opened=0,closed=0,mapped=0,unmapped=0;static bool mapFail=false;
static int ps4jvm_io_stat(const char*,Ps4jvmIoStat*s){s->st_mode=0100600;s->st_size=image.size();return 0;}
static int ps4jvm_io_fstat(int,Ps4jvmIoStat*s){return ps4jvm_io_stat("",s);}
static int testOpen(const char*,int){opened++;return 3;}
static ssize_t testRead(int,void*dst,size_t n){assert(n<=8);memcpy(dst,image.data(),n);return n;}
static int testClose(int){closed++;return 0;}
static void*testMap(void*,size_t n,int prot,int flags,int,int){assert(n==image.size()&&prot==1&&flags==1);if(mapFail){errno=ENOMEM;return MAP_FAILED;}mapped++;return image.data();}
static int testUnmap(void*p,size_t n){assert(p==image.data()&&n==image.size());unmapped++;return 0;}
#define open testOpen
#define read testRead
#define close testClose
#define mmap testMap
#define munmap testUnmap
'''
text=prefix
for ns,row in [('old',report['oldSource']),('candidate',report['source'])]:
 source=Path(row['path']).read_text();literal=__import__('re').search(r'const uint64_t pinned_image_bytes = \d+ULL;',source)[0]
 text+='namespace '+ns+' {\nstruct State{int image_map_code,image_unmap_code;uint64_t image_mapped_bytes;}zero_state={};\n'+literal+'\nint native_error(int r){return r==0?0:errno>0?errno:EIO;}\n'
 for signature in ['int regular_file(', 'int validate_image(']:text+=helper.extract_function(source,signature)+'\n'
 text+='}\n'
text+=r'''
int main(){
 image.resize(IMAGE_SIZE);const unsigned char header[8]={0xda,0xda,0xfe,0xca,0,0,1,0};memcpy(image.data(),header,8);uint64_t seen=0;
 assert(old::validate_image("/app0/runtime",IMAGE_SIZE,&seen)==EPROTO&&opened==0&&seen==IMAGE_SIZE);
 assert(candidate::validate_image("/app0/runtime",IMAGE_SIZE,&seen)==0&&opened==closed&&mapped==unmapped&&candidate::zero_state.image_mapped_bytes==IMAGE_SIZE);
 assert(candidate::validate_image("/app0/runtime",35736145,&seen)==EPROTO);
 image[0]=0;assert(candidate::validate_image("/app0/runtime",IMAGE_SIZE,&seen)==EPROTO&&opened==closed);image[0]=header[0];
 mapFail=true;assert(candidate::validate_image("/app0/runtime",IMAGE_SIZE,&seen)==ENOMEM&&opened==closed&&mapped==unmapped);
 puts("RUNTIME_CONTRACT_REFERENCE_PASS oldImageRejected92=true newImageValidated=true wrongSizeRejected=true corruptHeaderRejected=true mapFailureRejected=true descriptorsClosed=true physicalPS4=false");
}
'''
text=text.replace('IMAGE_SIZE',str(report['image']['bytes']));p=out/'actual-validator-reference.cpp';p.write_text(text);commands=[]
for command,label in [([LLVM/'clang++.exe','-std=c++17','-O2','-static',p,'-o',out/'reference.exe'],'compile'),([out/'reference.exe'],'execute')]:
 command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
target=ROOT/'artifacts/runtime-image-contract-reference-2.11-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,contract=bind(ROOT/'artifacts/runtime-image-contract-2.11-v2.json'),generatedReference=bind(p),commands=commands,physicalPs4Verified=False),indent=2)+'\n');print(target)
