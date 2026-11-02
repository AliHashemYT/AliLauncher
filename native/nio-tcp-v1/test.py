"""Execute production TCP/helper bodies with real JNI/source address classes."""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,os,re,subprocess,zipfile
from build import ROOT,HERE,SOURCE,SDK,LLVM,JDK,binding
def main():
 target=ROOT/'artifacts/nio-tcp-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/nio-tcp-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  v=binding(p)
  if row:assert v==row,str(p)
  if v['path'] in inputs:assert inputs[v['path']]==v
  inputs[v['path']]=v;return v
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);bind(HERE/'build.py');build=read('nio-tcp-build-v1.json');address=read('inet-address-build-v1.json');stream=read('nio-stream-build-v1.json');image=read('java-xml-image-v1.json')
 for row in build['inputs']:bind(row['path'],row)
 env=dict(os.environ);env['PATH']=str(JDK/'bin')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
  log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
 helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
 spec=importlib.util.spec_from_file_location('tcp_reference_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 # The tested structures are extracted from the exact bound SDK. No host socket
 # header, Winsock constants or ABI is allowed at this seam.
 includes=SDK/'include';texts={}
 for name in ('sys/socket.h','netinet/in.h','poll.h','bits/socket.h','bits/errno.h'):
  p=includes/name;bind(p);texts[name]=p.read_text()
 def structure(file,signature):return extract.extract_function(texts[file],signature)+';\n'
 text='#pragma once\n#include <stdint.h>\n#include <stddef.h>\ntypedef unsigned socklen_t;\ntypedef unsigned char sa_family_t;\ntypedef uint16_t in_port_t;\ntypedef uint32_t in_addr_t;\n'
 for f,s in [('sys/socket.h','struct sockaddr {'),('netinet/in.h','struct in_addr {'),('netinet/in.h','struct sockaddr_in {'),('netinet/in.h','struct in6_addr {'),('netinet/in.h','struct sockaddr_in6 {'),('poll.h','struct pollfd {')]:
  try:text+=structure(f,s)
  except RuntimeError:
   assert s=='struct sockaddr {'
   # The public SDK declares sockaddr in bits/socket.h.
   text+=structure('bits/socket.h',s)
 text+='typedef union { struct sockaddr sa; struct sockaddr_in sa4; struct sockaddr_in6 sa6; } SOCKETADDRESS;\nstruct iovec { void* iov_base; size_t iov_len; };\n'
 constants={}
 for f,raw in texts.items():
  for m in re.finditer(r'^#\s*define\s+([A-Z][A-Z0-9_]*)\s+(-?(?:0x[0-9a-fA-F]+|0[0-7]+|[1-9][0-9]*|0))\b',raw,re.M):
   n,v=m[1],m[2]
   needed={'PF_INET','PF_INET6','AF_INET','AF_INET6','SOCK_STREAM','SOCK_DGRAM','SOL_SOCKET','SO_ERROR','SO_REUSEADDR','IPPROTO_IPV6','IPV6_V6ONLY','SHUT_RD','SHUT_WR','SHUT_RDWR','POLLIN','POLLOUT','POLLHUP','POLLERR','POLLNVAL','EINTR','EAGAIN','ECONNRESET','EPIPE','EIO','EMFILE','EACCES','EADDRINUSE','EINPROGRESS','ECONNREFUSED','ETIMEDOUT','EHOSTUNREACH','ENOTCONN','ECONNABORTED','EBADF','EPROTO','EADDRNOTAVAIL','EINVAL'}
   if n not in needed:continue
   value=int(v,8 if len(v)>1 and v.startswith('0') and not v.startswith('0x') else 0)
   if n in constants:assert constants[n]==value,(n,constants[n],value)
   constants[n]=value
 for n in ('AF_INET','AF_INET6'):
  alias=re.search(r'^#\s*define\s+'+n+r'\s+(PF_INET6?)\b',texts['sys/socket.h'],re.M);assert alias,n
  constants[n]=constants[alias[1]]
 for n,v in constants.items():text+='#undef '+n+'\n#define '+n+' '+str(v)+'\n'
 text+='#undef EWOULDBLOCK\n#define EWOULDBLOCK EAGAIN\n#define INADDR_ANY 0\n'
 event=out/'target_socket_types.h';event.write_text(text);bind(event)
 headers=Path(build['outputDirectory'])/'headers';addrheaders=Path(address['outputDirectory'])/'headers'
 common='#include "reference_net.h"\n#include "nio.h"\n'
 units=[];body_proofs=[]
 for unit in build['units']:
  p=Path(unit['source']['path']);code=p.read_text();notice=code.split('*/',1)[0]+'*/\n';part=notice+common
  if p.name=='tcp_net.c':
   part+='static jclass isa_class;\nstatic jmethodID isa_ctorID;\n'
   for signature in ('static jint handleSocketErrorWithMessage(', 'jint handleSocketError('):
    part+=extract.extract_function(code,signature)+'\n'
   selected=[r for r in build['jniMethods'] if r['clazz']=='Net']
  elif p.name=='tcp_dispatcher.c':
   part+='#include "sun_nio_ch_SocketDispatcher.h"\n#include "sun_nio_ch_FileDispatcherImpl.h"\n'
   selected=[r for r in build['jniMethods'] if r['clazz']!='Net']
   part+=extract.extract_function(code,'jlong\nconvertLongReturnVal(')+'\n'
  else:
   part+='#include "java_net_InetAddress.h"\n'
   selected=[]
   for signature in ('int getInetAddress_addr(', 'int getInetAddress_family(', 'void setInetAddress_family(', 'unsigned int getInet6Address_scopeid(', 'jboolean setInet6Address_scopeid(', 'jboolean getInet6Address_ipaddress(', 'jboolean setInet6Address_ipaddress(', 'int\nNET_IsIPv4Mapped(', 'int\nNET_IPv4MappedToIPv4(', 'int\nNET_Bind('):
    part+=extract.extract_function(code,signature)+'\n'
   for signature,typ in [('NET_SockaddrToInetAddress(','jobject'),('NET_GetPortFromSockaddr(','jint'),('NET_InetAddressToSockaddr(','int')]:
    part+='JNIEXPORT '+typ+' JNICALL\n'+extract.extract_function(code,signature)+'\n'
  for row in selected:
   body=extract.extract_function(code,row['symbol']+'(');adapted=body
   if row['symbol']=='Java_sun_nio_ch_Net_bind0':
    assert adapted.count('jobject iao, int port)')==1
    adapted=adapted.replace('jobject iao, int port)','jobject iao, jint port)')
   part+='JNIEXPORT '+row['returnType']+' JNICALL\n'+adapted+'\n'
   body_proofs.append(dict(symbol=row['symbol'],sha256=__import__('hashlib').sha256(body.encode()).hexdigest()))
  dst=out/p.name;dst.write_text(part);bind(dst);units.append(dst)
 # Actual3 initializer units plus their existing actual field setters/cache.
 for unit in address['units'][:3]:
  p=Path(unit['source']['path']);bind(p,unit['source']);dst=out/('address-'+p.name);dst.write_bytes(p.read_bytes());bind(dst);units.append(dst)
 helperpath=Path(address['outputDirectory'])/'inet_helpers.c';bind(helperpath);raw=helperpath.read_text()
 code=raw.split('*/',1)[0]+'*/\n'+common+'static int initialized=0;\n'
 for sig in ('JNIEXPORT void JNICALL initInetAddressIDs(', 'void setInetAddress_addr(', 'void setInetAddress_hostName('):code+=extract.extract_function(raw,sig)+'\n'
 p=Path(stream['units'][0]['source']['path']);bind(p,stream['units'][0]['source']);code+=extract.extract_function(p.read_text(),'jint\nconvertReturnVal(')+'\n'
 dst=out/'existing_cache_and_conversion.c';dst.write_text(code);bind(dst);units.append(dst)
 shim=out/'shim';shim.mkdir();ref=HERE/'reference_net.h';bind(ref);(shim/'net_util.h').write_bytes(ref.read_bytes());bind(shim/'net_util.h')
 flags=['-O1','-g','-D_ALLBSD_SOURCE=1']
 for p in (shim,HERE,out,headers,addrheaders,JDK/'include',JDK/'include/win32',SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/windows/native/libjava',SOURCE/'src/java.base/share/native/libnio/ch'):
  flags+=['-I',p]
 objects=[];fixture=HERE/'reference_fixture.cpp';bind(fixture)
 for p in [*units,fixture]:
  obj=out/(p.stem+'.o');cpp=p.suffix=='.cpp';run([LLVM/('clang++.exe' if cpp else 'clang.exe'),'-std='+('c++17' if cpp else 'c11'),*flags,'-c',p,'-o',obj],'compile-'+p.stem);bind(obj);objects.append(obj)
 exe=out/'reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe);bind(JDK/'bin/server/jvm.dll')
 patch=out/'patch-java-base';classes=[]
 base=image['javaBaseJmod'];bind(base['path'],base)
 with zipfile.ZipFile(base['path']) as z:
  for name in z.namelist():
   if name.startswith('classes/java/net/Inet') and name.endswith('.class'):
    dst=patch/name.removeprefix('classes/');dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(name));classes.append(bind(dst))
 assert len(classes)>=15
 execution=run([exe,JDK/'bin/server/jvm.dll',patch],'execute')
 match=re.search(r'TCP_NATIVE_REFERENCE_PASS checks=(\d+) create=0 destroy=0',execution);assert match
 for row in inputs.values():assert binding(row['path'])==row
 value=dict(schema=1,status='passed_actual_tcp_bodies_with_real_jni_source_addresses_and_injected_os',build=bind(ROOT/'artifacts/nio-tcp-build-v1.json'),checks=int(match[1]),
  productionJniBodies=body_proofs,sourceAddressClasses=classes,targetConstants=constants,osBoundaryInjected=True,actualDesktopJniExecuted=True,
  hostNetworkingUsed=False,consoleTested=False,nativePlay=False,hostDeclarationAdaptation='Net.bind0 int port becomes jint port because host Windows JNI typedefs jint as32-bit long; target int32 ABI and statements unchanged',inputs=list(inputs.values()),commands=commands,outputDirectory=str(out),execution=execution.strip(),
  scope='Actual selected transport/dispatcher/helpers and old class/field initializers execute against exact source-built address class bytes with real JNI. BSD structures/constants extracted from SDK; OS calls injected. This establishes C/JNI error/ownership/address/data behavior, not target TCP, Java SocketChannel linkage, DNS/TLS or complete socket options.')
 target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],checks=value['checks'],report=str(target))))
if __name__=='__main__':main()

