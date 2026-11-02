"""Compile the real pinned IPv4 TCP/channel closure and preserve selector units.

The existing Net initializer object is extended, never duplicated. No TLS,
DNS query, entropy, Java image or target execution is provided by this build.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';SDK=ROOT/'.deps/openorbis-0.5.4'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
NEW={
 'Net':{'isIPv6Available0':'()Z','isReusePortAvailable0':'()Z','socket0':'(ZZZZ)I',
 'bind0':'(Ljava/io/FileDescriptor;ZZLjava/net/InetAddress;I)V','listen':'(Ljava/io/FileDescriptor;I)V',
 'connect0':'(ZLjava/io/FileDescriptor;Ljava/net/InetAddress;I)I',
 'accept':'(Ljava/io/FileDescriptor;Ljava/io/FileDescriptor;[Ljava/net/InetSocketAddress;)I',
 'localPort':'(Ljava/io/FileDescriptor;)I','localInetAddress':'(Ljava/io/FileDescriptor;)Ljava/net/InetAddress;',
 'remotePort':'(Ljava/io/FileDescriptor;)I','remoteInetAddress':'(Ljava/io/FileDescriptor;)Ljava/net/InetAddress;',
 'shutdown':'(Ljava/io/FileDescriptor;I)V','poll':'(Ljava/io/FileDescriptor;IJ)I','pollConnect':'(Ljava/io/FileDescriptor;J)Z'},
 'SocketDispatcher':{'read0':'(Ljava/io/FileDescriptor;JI)I','readv0':'(Ljava/io/FileDescriptor;JI)J'},
 'FileDispatcherImpl':{'writev0':'(Ljava/io/FileDescriptor;JI)J'}}
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/nio-tcp-build-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/nio-tcp-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[];functions=[];patches=[]
 def bind(p,row=None):
  v=binding(p)
  if row:assert v==row,str(p)
  if v['path'] in inputs:assert inputs[v['path']]==v
  inputs[v['path']]=v;return v
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);selector=read('nio-selector-build-v1.json');address=read('inet-address-build-v1.json');image=read('java-xml-image-v1.json')
 spec=importlib.util.spec_from_file_location('old_selector_source',ROOT/'native/nio-selector-v1/build.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);bind(ROOT/'native/nio-selector-v1/build.py')
 methods={k:dict(v) for k,v in NEW.items()};methods['Net']={**old.METHODS['Net'],**methods['Net']}
 tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
 blobs={l.split('\t',1)[1]:l.split('\t',1)[0].split()[2] for l in tree.splitlines()}
 def pinned(p):
  p=Path(p).resolve();raw=p.read_bytes().replace(b'\r\n',b'\n')
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[p.relative_to(SOURCE).as_posix()],str(p)
  return bind(p)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180)
  log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
 helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
 spec=importlib.util.spec_from_file_location('tcp_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 staged=out/'staged';headers=out/'headers';java=[]
 for name in (*methods,'IOStatus'):
  branch='unix' if name in ('SocketDispatcher','FileDispatcherImpl') else 'share'
  src=SOURCE/('src/java.base/'+branch+'/classes/sun/nio/ch')/(name+'.java');pinned(src)
  dst=staged/'sun/nio/ch'/src.name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(src.read_bytes());bind(dst);java.append(dst)
 jmods=Path(image['javaBaseJmod']['path']).parent
 for n in ('java.base','java.xml','java.desktop','java.logging','java.management','jdk.unsupported'):bind(jmods/(n+'.jmod'))
 run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','--patch-module','java.base='+str(staged),'-implicit:none','-source','17','-target','17','-h',headers,'-d',out/'header-classes',*java],'generate-pinned-headers')
 inventory=[]
 for name,chosen in methods.items():
  h=headers/('sun_nio_ch_'+name+'.h');bind(h)
  entries=re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',h.read_text())
  found=[dict(clazz=name,method=n,descriptor=d,returnType=t,symbol=s,arguments=a.strip()) for n,d,t,s,a in entries if n in chosen]
  assert {r['method']:r['descriptor'] for r in found}==chosen;inventory+=found
 def notice(p):return p.read_text().split('*/',1)[0]+'*/\n'
 def pick(p,s):
  pinned(p);text=extract.extract_function(p.read_text(),s);functions.append(dict(source=binding(p),signature=s,bodySha256=hashlib.sha256(text.encode()).hexdigest()));return text
 unix=SOURCE/'src/java.base/unix/native/libnio/ch';sharednet=SOURCE/'src/java.base/share/native/libnet';unixnet=SOURCE/'src/java.base/unix/native/libnet'
 units=[];net=unix/'Net.c'
 prefix='''
#include <poll.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <string.h>
#include <strings.h>
#include <unistd.h>
#include <limits.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include "jni.h"
#include "jni_util.h"
#include "jlong.h"
#include "nio.h"
#include "nio_util.h"
#include "net_util.h"
#include "sun_nio_ch_Net.h"
#include "socket_abi.h"
static jclass isa_class;
static jmethodID isa_ctorID;
'''
 bind(HERE/'socket_abi.h');text=notice(net)+prefix
 for signature in ('static jint handleSocketErrorWithMessage(', 'jint handleSocketError('):text+=pick(net,signature)+'\n'
 for row in inventory:
  if row['clazz']!='Net':continue
  body=pick(net,row['symbol']+'(')
  if row['method']=='poll':
   a='    struct pollfd pfd;';assert body.count(a)==1;body=body.replace(a,'    struct pollfd pfd = {0};');patches.append('Initialize poll output flags before the OS call')
  if row['method']=='accept':
   a='    setfdval(env, newfdo, newfd);\n';assert body.count(a)==1;body=body.replace(a,'')
   body=body.replace('    CHECK_NULL_RETURN(remote_ia, IOS_THROWN);','    if (remote_ia == NULL) goto failed;')
   body=body.replace('    CHECK_NULL_RETURN(isa, IOS_THROWN);','    if (isa == NULL) goto failed;')
   a='    (*env)->SetObjectArrayElement(env, isaa, 0, isa);';assert body.count(a)==1
   body=body.replace(a,a+'\n    if ((*env)->ExceptionCheck(env)) goto failed;\n    setfdval(env, newfdo, newfd);\n    if ((*env)->ExceptionCheck(env)) goto failed;')
   a='    return 1;\n}';assert body.count(a)==1
   body=body.replace(a,'    return 1;\nfailed:\n    { int saved = errno; close(newfd); errno = saved; }\n    return IOS_THROWN;\n}')
   patches.append('accept publishes the descriptor after successful Java address/array allocation; closes newly accepted descriptor on conversion/allocation/publication failure')
  text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n'
 dst=out/'tcp_net.c';dst.write_text(text);bind(dst);units.append(dst)
 dispatcher=unix/'SocketDispatcher.c';text=notice(dispatcher)+'''
#include <sys/types.h>
#include <sys/uio.h>
#include <unistd.h>
#include "jni.h"
#include "jni_util.h"
#include "jlong.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_SocketDispatcher.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
'''
 for row in inventory:
  if row['clazz']=='Net':continue
  src=dispatcher if row['clazz']=='SocketDispatcher' else unix/'FileDispatcherImpl.c'
  text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+pick(src,row['symbol']+'(')+'\n'
 text+=pick(unix/'IOUtil.c','jlong\nconvertLongReturnVal(')+'\n'
 dst=out/'tcp_dispatcher.c';dst.write_text(text);bind(dst);units.append(dst)
 src=sharednet/'net_util.c';text=notice(src)+'''
#include "net_util.h"
#include <string.h>
#include "java_net_InetAddress.h"
extern jfieldID ia_holderID;
'''
 for signature in ('int getInetAddress_addr(', 'int getInetAddress_family(', 'void setInetAddress_family(', 'unsigned int getInet6Address_scopeid(', 'jboolean setInet6Address_scopeid(', 'jboolean getInet6Address_ipaddress(', 'jboolean setInet6Address_ipaddress('):
  text+=pick(src,signature)+'\n'
 for signature in ('NET_SockaddrToInetAddress(', 'NET_GetPortFromSockaddr('):
  # These public helpers have JNIEXPORT/JNICALL on a separate preceding line.
  result='jobject' if 'ToInetAddress' in signature else 'jint'
  text+='JNIEXPORT '+result+' JNICALL\n'+pick(src,signature)+'\n'
 src=unixnet/'net_util_md.c';text+=notice(src)
 for signature in ('int\nNET_IsIPv4Mapped(', 'int\nNET_IPv4MappedToIPv4('):
  text+=pick(src,signature)+'\n'
 body=pick(src,'NET_InetAddressToSockaddr(')
 for anchor,extra in [('        sa->sa6.sin6_family = AF_INET6;','\n        sa->sa6.sin6_len = sizeof(struct sockaddr_in6);'),('        sa->sa4.sin_family = AF_INET;','\n        sa->sa4.sin_len = sizeof(struct sockaddr_in);')]:
  assert body.count(anchor)==1;body=body.replace(anchor,anchor+extra)
 text+='JNIEXPORT int JNICALL\n'+body+'\n'+pick(src,'int\nNET_Bind(')+'\n'
 patches.append('Real address conversion sets the public BSD sockaddr length bytes for IPv4/IPv6; IPv6 availability remains disabled by the existing policy')
 dst=out/'tcp_address_helpers.c';dst.write_text(text);bind(dst);units.append(dst)
 initializer=json.loads((ROOT/'artifacts/nio-initializers-build-v1.json').read_text());bind(ROOT/'artifacts/nio-initializers-build-v1.json')
 constants=Path(initializer['outputDirectory'])/'headers';bind(constants/'classfile_constants.h')
 addressheaders=Path(address['outputDirectory'])/'headers'
 includes=[headers,HERE,constants,addressheaders,ROOT/'native/ps4',*[SOURCE/p for p in ('src/java.base/share/native/include','src/java.base/unix/native/include','src/java.base/share/native/libjava','src/java.base/unix/native/libjava','src/hotspot/share/include','src/hotspot/os/posix/include','src/java.base/share/native/libnet','src/java.base/unix/native/libnet','src/java.base/share/native/libnio/ch','src/java.base/unix/native/libnio/ch')]]
 flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-isysroot',SDK,'-isystem',SDK/'include']
 for p in includes:flags+=['-I',p]
 compiled=[]
 for src in units:
  obj=out/(src.stem+'.o');run([LLVM/'clang.exe',*flags,'-H','-c',src,'-o',obj],'compile-'+src.stem)
  for line in Path(commands[-1]['log']['path']).read_text().splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():
    p=Path(m[1]);pinned(p) if p.is_relative_to(SOURCE) else bind(p)
  compiled.append(dict(source=bind(src),object=bind(obj)))
 reused=[]
 for u in selector['units']:
  if Path(u['source']['path']).name in ('kqueue.c','selector_pipe.c'):
   bind(u['source']['path'],u['source']);bind(u['object']['path'],u['object']);reused.append(u)
 assert len(reused)==2
 archive=out/'libnio-tcp-selector-orbis-v1.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in reused+compiled]],'archive');bind(archive)
 nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'defined-symbols')
 names=sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M)))
 added=sorted('Java_sun_nio_ch_'+clazz+'_'+method for clazz,v in NEW.items() for method in v)
 assert len(added)==17 and len(names)==37 and set(names)==set(selector['nativeBindings'])|set(added)
 for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):pinned(SOURCE/name)
 for row in list(inputs.values()):assert binding(row['path'])==row
 value=dict(schema=1,status='compiled_pinned_tcp_closure_with_preserved_selector_units',sourceCommit=PIN,outputDirectory=str(out),
  archive=bind(archive),units=compiled,reusedUnits=reused,generatedHeaders=[bind(p) for p in headers.glob('*.h')],
  jniMethods=inventory,addedBindings=added,addedBindingCount=17,nativeBindings=names,bindingCount=37,
  replacedArchive=selector['archive'],replacedNetUnit=selector['units'][2],baselineSelector=bind(ROOT/'artifacts/nio-selector-build-v1.json'),
  upstreamFunctions=functions,patches=patches,inputs=list(inputs.values()),commands=commands,
  ipv6AvailablePolicy=address['ipv6AvailablePolicy'],consoleTested=False,javaImageChanged=False,nativePlay=False,
  scope='Real pinned nonblocking TCP/channel subset plus shared address conversion and error mapping. Old Net9 methods are retained in one extended object; actual old queue/pipe objects reused. Compile only, not target networking or complete transport/option/TLS support. Strict current link and real-body references required.')
 target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],added=17,report=str(target))))
if __name__=='__main__':main()

