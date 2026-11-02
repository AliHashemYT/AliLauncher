"""Batch the remaining positioned-write and scatter-read FileDispatcher JNI."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';SOURCE=ROOT/'.deps/openjdk17-bsd';PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-world-io-native-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-io-native-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};commands=[]
 def bind(p):v=binding(p);inputs[v['path']]=v;return v
 oldp=ROOT/'artifacts/nio-stream-build-v1.json';old=json.loads(oldp.read_text());bind(oldp);bind(__file__);helper=ROOT/'native/openjdk/prepare-source.py';bind(helper);spec=importlib.util.spec_from_file_location('world_io_extract',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 p=SOURCE/'src/java.base/unix/native/libnio/ch/FileDispatcherImpl.c';canonical=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'show',PIN+':'+p.relative_to(SOURCE).as_posix()]);assert p.read_bytes().replace(b'\r\n',b'\n')==canonical.replace(b'\r\n',b'\n');bind(p);text=p.read_text()
 header=Path(old['outputDirectory'])/'headers/sun_nio_ch_FileDispatcherImpl.h';bind(header);bodies=[];methods=[]
 for name,ret,descriptor in [('pwrite0','jint','(Ljava/io/FileDescriptor;JIJ)I'),('readv0','jlong','(Ljava/io/FileDescriptor;JI)J')]:
  assert re.search(r'Method:\s+'+name+r'\s+\* Signature:\s+'+re.escape(descriptor),header.read_text());symbol='Java_sun_nio_ch_FileDispatcherImpl_'+name;body=m.extract_function(text,symbol+'(');bodies.append('JNIEXPORT '+ret+' JNICALL\n'+body+'\n');methods.append(dict(symbol=symbol,descriptor=descriptor,bodySha256=hashlib.sha256(body.encode()).hexdigest()))
 src=out/'world_file_dispatcher.c';src.write_text(text.split('*/',1)[0]+'*/\n'+'''#include <sys/types.h>
#include <sys/uio.h>
#include <unistd.h>
#include <stddef.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
#define pwrite64 pwrite
_Static_assert(sizeof(off_t)==8 && sizeof(struct iovec)==16 && offsetof(struct iovec,iov_len)==8,"PS4 64-bit file/iovec ABI");
'''+''.join(bodies));bind(src);c=list(next(r['command'] for r in old['commands'] if '-c' in r['command']));obj=out/'world_file_dispatcher.o';c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(obj)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/'compile.log';log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
 for line in r.stderr.splitlines():
  mm=re.fullmatch(r'\.+ (.+)',line)
  if mm and Path(mm[1]).is_file():bind(mm[1])
 result=dict(schema=1,status='compiled_unchanged_pinned_bsd_positioned_write_and_scatter_read_jni',outputDirectory=str(out),sourceCommit=PIN,source=bind(src),upstreamSource=bind(p),builder=bind(__file__),object=bind(obj),nativeBindings=[x['symbol'] for x in methods],jniMethods=methods,generatedHeader=bind(header),existingFileDispatcherMethodsPreserved=True,additions=2,ioVecBytes=16,offsetBits=64,upstreamBodiesUnchanged=True,commands=commands,inputs=list(inputs.values()),consoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
