"""Add the pinned Net.available JNI body using the existing BSD ioctl adapter."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-socket-native-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-socket-native-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[];proof=[]
 def bind(p,row=None):
  v=binding(p);assert row is None or v==row
  assert v['path'] not in inputs or inputs[v['path']]==v
  inputs[v['path']]=v;return v
 bind(__file__);oldp=ROOT/'artifacts/nio-tcp-build-v1.json';bind(oldp);old=json.loads(oldp.read_text());helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
 spec=importlib.util.spec_from_file_location('socket_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 def source(rel):
  p=SOURCE/rel;raw=p.read_bytes();canonical=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+rel]);assert raw.replace(b'\r\n',b'\n')==canonical.replace(b'\r\n',b'\n');bind(p);return p.read_text()
 net=source('src/java.base/unix/native/libnio/ch/Net.c');util=source('src/java.base/unix/native/libnet/net_util_md.c')
 body=extract.extract_function(net,'Java_sun_nio_ch_Net_available(')
 helperbody=extract.extract_function(util,'int NET_SocketAvailable(')
 original=helperbody;assert helperbody.count('ioctl(s, FIONREAD, pbytes)')==1
 helperbody=helperbody.replace('ioctl(s, FIONREAD, pbytes)','ps4jvm_io_pending(s, pbytes)')
 header=Path(old['outputDirectory'])/'headers/sun_nio_ch_Net.h';bind(header);h=header.read_text();assert re.search(r'Method:\s+available\s+\* Signature:\s+\(Ljava/io/FileDescriptor;\)I',h)
 notice=lambda t:t.split('*/',1)[0]+'*/\n'
 text=notice(net)+notice(util)+'''#include <errno.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
#include "nio_util.h"
#include "net_util.h"
#include "sun_nio_ch_Net.h"
#include "orbis_io.h"
#define RESTARTABLE(cmd,result) do { do { result=(cmd); } while(result==-1 && errno==EINTR); } while(0)
'''+helperbody+'\nJNIEXPORT jint JNICALL\n'+body+'\n'
 src=out/'socket_available.c';src.write_text(text);bind(src);obj=out/'socket_available.o'
 c=list(next(r['command'] for r in old['commands'] if '-c' in r['command']));c[1:1]=['-I',str(ROOT/'native/libjava')];c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(obj)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');bind(c[0]);r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/'compile.log';log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);bind(obj)
 for l in r.stderr.splitlines():
  m=re.fullmatch(r'\.+ (.+)',l)
  if m and Path(m[1]).is_file():bind(m[1])
 report=dict(schema=1,status='compiled_pinned_available_with_existing_guarded_bsd_adapter',sourceCommit=PIN,outputDirectory=str(out),source=bind(src),object=bind(obj),jniBodySha256=hashlib.sha256(body.encode()).hexdigest(),originalHelperSha256=hashlib.sha256(original.encode()).hexdigest(),helperReplacement='ioctl(s,FIONREAD,pbytes) -> ps4jvm_io_pending(s,pbytes), retry/error semantics unchanged',jniSymbol='Java_sun_nio_ch_Net_available',descriptor='(Ljava/io/FileDescriptor;)I',preservedIoAdapter=bind(ROOT/'native/libjava/orbis_io.cpp'),preservedIoHeader=bind(ROOT/'native/libjava/orbis_io.h'),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False)
 target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target))
if __name__=='__main__':main()
