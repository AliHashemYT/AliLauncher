"""Pinned BSD force/lock/release JNI; guarded native FreeBSD flock translator."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess,urllib.request
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SOURCE=ROOT/'.deps/openjdk17-bsd'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-file-force-native-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-file-force-native-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  v=binding(p);assert row is None or v==row
  assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 bind(__file__);oldp=ROOT/'artifacts/nio-stream-build-v1.json';bind(oldp);old=json.loads(oldp.read_text())
 helper=ROOT/'native/openjdk/prepare-source.py';bind(helper);spec=importlib.util.spec_from_file_location('force_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 rel='src/java.base/unix/native/libnio/ch/FileDispatcherImpl.c';p=SOURCE/rel;raw=p.read_bytes();canonical=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+rel]);assert raw.replace(b'\r\n',b'\n')==canonical.replace(b'\r\n',b'\n');bind(p);upstream=p.read_text()
 url='https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/fcntl.h';public=out/'upstream-freebsd9-fcntl.h.txt';public.write_bytes(urllib.request.urlopen(url,timeout=30).read());bind(public);text=public.read_text()
 assert all(x in text for x in ('F_RDLCK\t\t1','F_WRLCK\t\t3','F_UNLCK\t\t2','off_t\tl_start;','short\tl_type;','int\tl_sysid;'))
 header=Path(old['outputDirectory'])/'headers/sun_nio_ch_FileDispatcherImpl.h';bind(header);h=header.read_text()
 # Generate constants/declarations from the exact pinned Java source, not handwritten JNI signatures.
 staged=out/'staged';headers=out/'headers';java=[]
 for rel in ('src/java.base/share/classes/java/lang/Long.java','src/java.base/unix/classes/sun/nio/ch/FileKey.java'):
  jp=SOURCE/rel;canonical=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+rel]);assert jp.read_bytes().replace(b'\r\n',b'\n')==canonical.replace(b'\r\n',b'\n');bind(jp)
  dest=staged/('java/lang/Long.java' if jp.name=='Long.java' else 'sun/nio/ch/FileKey.java');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(jp.read_bytes());java.append(dest);bind(dest)
 imagepath=ROOT/'artifacts/java-minecraft-text-image-v2.json';bind(imagepath);image=json.loads(imagepath.read_text());jmods=Path(image['outputDirectory'])/'jmods'
 javac=ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe';bind(javac)
 command=list(map(str,[javac,'--system','none','--module-path',jmods,'--patch-module','java.base='+str(staged),'-implicit:none','-h',headers,'-d',out/'classes',*java]));r=subprocess.run(command,capture_output=True,text=True,timeout=120);log=out/'generate-headers.log';log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
 long_header=headers/'java_lang_Long.h';long_text=long_header.read_text();assert '#define java_lang_Long_MAX_VALUE 9223372036854775807i64' in long_text
 # Windows javac emits an MS integer suffix; change spelling, not value, for target C.
 original_long=out/'java_lang_Long.windows.h.txt';original_long.write_text(long_text);bind(original_long)
 long_header.write_text(long_text.replace('i64','LL'))
 for hh in headers.glob('*.h'):bind(hh)
 methods=[dict(symbol='Java_sun_nio_ch_FileDispatcherImpl_'+n,descriptor=d) for n,d in [('force0','(Ljava/io/FileDescriptor;Z)I'),('truncate0','(Ljava/io/FileDescriptor;J)I'),('lock0','(Ljava/io/FileDescriptor;ZJJZ)I'),('release0','(Ljava/io/FileDescriptor;JJ)V')]]
 bodies=[];proof=[]
 for row in methods:
  name=row['symbol'].split('_')[-1];assert re.search(r'Method:\s+'+name+r'\s+\* Signature:\s+'+re.escape(row['descriptor']),h)
  original=extract.extract_function(upstream,row['symbol']+'(');body=original
  if name in ('lock0','release0'):
   assert body.count('struct flock64 fl;')==1;body=body.replace('struct flock64 fl;','struct Ps4javaNativeFileLock fl = {0};')
   assert body.count('fcntl(fd, cmd, &fl)')==1;body=body.replace('fcntl(fd, cmd, &fl)','ps4java_file_lock_native(fd, cmd, &fl)')
  elif name=='force0':
   # BSD maps fdatasync to fsync. The wrapper rejects malformed non-POSIX returns.
   body=body.replace('fdatasync(fd)','ps4java_file_force_native(fd)').replace('result = fsync(fd);','result = ps4java_file_force_native(fd);')
  bodies.append('JNIEXPORT '+('void' if name=='release0' else 'jint')+' JNICALL\n'+body+'\n');proof.append(dict(symbol=row['symbol'],upstreamBodySha256=hashlib.sha256(original.encode()).hexdigest(),selectedBodySha256=hashlib.sha256(body.encode()).hexdigest()))
 prefix='''#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
#include "java_lang_Long.h"
#include "native_lock.h"
#define off64_t off_t
#undef F_SETLK64
#undef F_SETLKW64
#define F_SETLK64 12
#define F_SETLKW64 13
#undef F_RDLCK
#undef F_WRLCK
#undef F_UNLCK
#define F_RDLCK 1
#define F_WRLCK 3
#define F_UNLCK 2
'''
 handle=extract.extract_function(upstream,'static jlong\nhandle(JNIEnv *env, jlong rv, char *msg)')
 prefix+='#define ftruncate64 ftruncate\n'
 src=out/'file_force_lock.c';src.write_text(upstream.split('*/',1)[0]+'*/\n'+prefix+handle+'\n'+''.join(bodies));bind(src)
 rel='src/java.base/unix/native/libnio/ch/FileKey.c';kp=SOURCE/rel;canonical=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'show',PIN+':'+rel]);assert kp.read_bytes().replace(b'\r\n',b'\n')==canonical.replace(b'\r\n',b'\n');bind(kp);keytext=kp.read_text();keybody=[]
 for name,descriptor in (('initIDs','()V'),('init','(Ljava/io/FileDescriptor;)V')):
  symbol='Java_sun_nio_ch_FileKey_'+name;original=extract.extract_function(keytext,symbol+'(');body=original
  if name=='init':body=body.replace('struct stat64 fbuf;','Ps4javaFileIdentity fbuf;').replace('fstat64(fdval(env, fdo), &fbuf)','ps4java_file_key_metadata(fdval(env, fdo), &fbuf)')
  methods.append(dict(symbol=symbol,descriptor=descriptor));proof.append(dict(symbol=symbol,upstreamBodySha256=hashlib.sha256(original.encode()).hexdigest(),selectedBodySha256=hashlib.sha256(body.encode()).hexdigest()));keybody.append('JNIEXPORT void JNICALL\n'+body+'\n')
 key=out/'file_key.c';key.write_text(keytext.split('*/',1)[0]+'*/\n'+'''#include <errno.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_FileKey.h"
#include "file_identity.h"
#define RESTARTABLE(cmd,result) do { do { result=(cmd); } while(result==-1 && errno==EINTR); } while(0)
static jfieldID key_st_dev,key_st_ino;
'''+''.join(keybody));bind(key)
 oldc=next(r['command'] for r in old['commands'] if '-c' in r['command']);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,n):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
  return r.stdout
 units=[]
 for source in (src,key,HERE/'native_lock.cpp',HERE/'file_identity.cpp'):
  bind(source);obj=out/(source.stem+'.o');c=list(oldc);c[1:1]=['-I',str(HERE),'-I',str(headers)]
  if source.suffix=='.cpp':c[0]=str(LLVM/'clang++.exe');c=[x.replace('-std=c11','-std=c++17') for x in c]
  c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-'+source.stem);units.append(dict(source=bind(source),object=bind(obj)))
 bind(HERE/'native_lock.h');nm=run([LLVM/'llvm-nm.exe','--defined-only',*[u['object']['path'] for u in units]],'symbols');exports=sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M)));assert exports==sorted(r['symbol'] for r in methods)
 for row in list(inputs.values()):assert binding(row['path'])==row
 result=dict(schema=1,status='compiled_pinned_bsd_file_force_truncate_locks_and_file_identity',sourceCommit=PIN,outputDirectory=str(out),source=bind(src),fileKeySource=bind(key),adapterSource=bind(HERE/'native_lock.cpp'),adapterHeader=bind(HERE/'native_lock.h'),fileIdentitySource=bind(HERE/'file_identity.cpp'),fileIdentityHeader=bind(HERE/'file_identity.h'),publicAbiSource=bind(public),publicAbiSourceUrl=url,units=units,objects=[u['object'] for u in units],nativeBindings=exports,jniMethods=methods,bindingCount=6,upstreamFunctions=proof,generatedHeader=bind(header),generatedKeyHeader=bind(headers/'sun_nio_ch_FileKey.h'),generatedLongHeader=bind(headers/'java_lang_Long.h'),nativeFlockSize=32,nativeFlockOffsets=dict(start=0,length=8,pid=16,type=20,whence=22,sysid=24),nativeLockTypes=dict(shared=1,exclusive=3,unlock=2),nativeFcntlCommands=dict(nonblocking=12,blocking=13),rawFcntlSymbol='fcntl',rawFsyncSymbol='fsync',sdkFlockNeverPassedToKernel=True,metadataFalseUsesRealFsync=True,forceErrorsPreserveUpstreamIoStatus=True,lockErrorsPreserveUpstreamNoLockAndInterrupted=True,fileKeyUsesGuardedNativeStat=True,commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target))
if __name__=='__main__':main()
