"""Compile pinned get/set socket-option bodies and their real BSD helpers."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SRC=ROOT/'.deps/openjdk17-bsd';SDK=ROOT/'.deps/openorbis-0.5.4'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
METHODS={'getIntOption0':'(Ljava/io/FileDescriptor;ZII)I','setIntOption0':'(Ljava/io/FileDescriptor;ZIIIZ)V'}

def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
 target=ROOT/'artifacts/nio-socket-options-build-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/nio-socket-options-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  value=binding(p)
  if row:assert row==value,str(p)
  if value['path'] in inputs:assert inputs[value['path']]==value
  inputs[value['path']]=value;return value
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);image=read('java-xml-image-v1.json');initializers=read('nio-initializers-build-v1.json')
 helper=ROOT/'native/openjdk/prepare-source.py';bind(helper);spec=importlib.util.spec_from_file_location('actual_options_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 tree=subprocess.check_output(['git','-c','safe.directory='+str(SRC),'-C',str(SRC),'ls-tree','-r',PIN],text=True)
 blobs={l.split('\t',1)[1]:l.split('\t',1)[0].split()[2] for l in tree.splitlines()}
 def pinned(p):
  p=Path(p).resolve();raw=p.read_bytes().replace(b'\r\n',b'\n')
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[p.relative_to(SRC).as_posix()],str(p)
  return bind(p)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
 source=SRC/'src/java.base/share/classes/sun/nio/ch/Net.java';pinned(source)
 staged=out/'staged/sun/nio/ch/Net.java';staged.parent.mkdir(parents=True);staged.write_bytes(source.read_bytes());bind(staged)
 jmods=Path(image['javaBaseJmod']['path']).parent
 for name in ('java.base','java.xml','java.desktop','java.logging','java.management','jdk.unsupported'):bind(jmods/(name+'.jmod'))
 headers=out/'headers';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','--patch-module','java.base='+str(out/'staged'),'-implicit:none','-source','17','-target','17','-h',headers,'-d',out/'header-classes',staged],'generate-pinned-headers')
 header=headers/'sun_nio_ch_Net.h';bind(header);found=re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',header.read_text())
 inventory=[dict(method=n,descriptor=d,returnType=t,symbol=s,arguments=a.strip()) for n,d,t,s,a in found if n in METHODS]
 assert {r['method']:r['descriptor'] for r in inventory}==METHODS
 source=SRC/'src/java.base/unix/native/libnio/ch/Net.c';pinned(source)
 util=SRC/'src/java.base/unix/native/libnet/net_util_md.c';pinned(util)
 notice=lambda p:p.read_text().split('*/',1)[0]+'*/\n'
 prefix='''#include <sys/types.h>
#include <sys/socket.h>
#include <sys/param.h>
#if __has_include(<sys/sysctl.h>)
#include <sys/sysctl.h>
#endif
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <stddef.h>
#include "jni.h"
#include "jni_util.h"
#include "net_util.h"
#include "nio_util.h"
#include "sun_nio_ch_Net.h"
_Static_assert(sizeof(socklen_t)==4,"socklen32");
_Static_assert(sizeof(struct linger)==8,"linger8");
_Static_assert(offsetof(struct linger,l_onoff)==0,"linger-onoff0");
_Static_assert(offsetof(struct linger,l_linger)==4,"linger-value4");
'''
 code=notice(source)+prefix;functions=[]
 for row in inventory:
  body=extract.extract_function(source.read_text(),row['symbol']+'(')
  code+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n';functions.append(dict(source=binding(source),signature=row['symbol']+'(',bodySha256=hashlib.sha256(body.encode()).hexdigest()))
 code+=notice(util)
 for signature in ('int\nNET_GetSockOpt(', 'int\nNET_SetSockOpt('):
  body=extract.extract_function(util.read_text(),signature);code+=body+'\n';functions.append(dict(source=binding(util),signature=signature,bodySha256=hashlib.sha256(body.encode()).hexdigest()))
 unit=out/'socket_options.c';unit.write_text(code);bind(unit)
 constants=Path(initializers['outputDirectory'])/'headers';bind(constants/'classfile_constants.h')
 include=[headers,constants,*[SRC/p for p in ('src/java.base/share/native/include','src/java.base/unix/native/include','src/hotspot/share/include','src/hotspot/os/posix/include','src/java.base/share/native/libjava','src/java.base/unix/native/libjava','src/java.base/share/native/libnet','src/java.base/unix/native/libnet','src/java.base/share/native/libnio/ch','src/java.base/unix/native/libnio/ch')]]
 flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-isysroot',SDK,'-isystem',SDK/'include']
 for p in include:flags+=['-I',p]
 obj=out/'socket_options.o';run([LLVM/'clang.exe',*flags,'-H','-c',unit,'-o',obj],'compile-real-options');bind(obj)
 for line in Path(commands[-1]['log']['path']).read_text().splitlines():
  match=re.fullmatch(r'\.+ (.+)',line)
  if match and Path(match[1]).is_file():
   p=Path(match[1]);pinned(p) if p.is_relative_to(SRC) else bind(p)
 archive=out/'libnio-socket-options-orbis-v1.a';run([LLVM/'llvm-ar.exe','rcs',archive,obj],'archive');bind(archive)
 nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'defined-symbols');names=sorted(r['symbol'] for r in inventory)
 assert sorted(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M))==names
 for n in ('NET_GetSockOpt','NET_SetSockOpt'):assert re.search(r'\bT\s+'+n+r'$',nm,re.M)
 for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):pinned(SRC/name)
 for row in inputs.values():assert binding(row['path'])==row
 value=dict(schema=1,status='compiled_pinned_socket_option_jni_and_bsd_helpers',sourceCommit=PIN,outputDirectory=str(out),archive=bind(archive),source=bind(unit),object=bind(obj),generatedHeader=bind(header),
  nativeBindings=names,bindingCount=2,jniMethods=inventory,upstreamFunctions=functions,productionBodiesChanged=False,lingerBytes=8,lingerOffsets=dict(l_onoff=0,l_linger=4),socklenBytes=4,
  targetSdkSocketConstants=True,sysctlHeaderAvailable=(SDK/'include/sys/sysctl.h').exists(),bufferLimitPolicy='Upstream BSD fallback caps send/receive buffer hints to64KiB when KIPC_MAXSOCKBUF is unavailable; receive floor1024.',javaImageChanged=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,
  scope='Real get/set integer/boolean/linger socket-option bodies plus unchanged BSD conversion helpers. Public SDK headers select platform constants and conditional logic. Actual-body reference and current strict linking are still required. No IP/multicast/IPv6 option correctness, target execution, DNS/TLS or game claim.')
 target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],bindings=2,report=str(target))))
if __name__=='__main__':main()
