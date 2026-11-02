"""Compile the complete datagram/multicast JNI closure from pinned OpenJDK."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess,importlib.util,os,re
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SRC=ROOT/'.deps/openjdk17-bsd';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/lan-native-build-1.75-v3.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/lan-native-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 spec=importlib.util.spec_from_file_location('extract',ROOT/'native/openjdk/prepare-source.py');ex=importlib.util.module_from_spec(spec);spec.loader.exec_module(ex)
 base=json.loads((ROOT/'artifacts/nio-tcp-build-v1.json').read_text());cmd=list(next(c['command']for c in base['commands']if '-c'in c['command']));cmd[1:1]=['-I',str(out)]
 # Declarations are supplied by the original body signatures; these generated
 # javah includes carry no constants for these classes. Validate all descriptors
 # separately against exact source-built class bytes in the reference.
 for n in ['NativeSocketAddress','DatagramChannelImpl','DatagramDispatcher']:(out/('sun_nio_ch_'+n+'.h')).write_text('/* Native declarations are retained in the original JNI definitions. */\n')
 files=[SRC/'src/java.base/share/native/libnio/ch/NativeSocketAddress.c',SRC/'src/java.base/unix/native/libnio/ch/DatagramChannelImpl.c',SRC/'src/java.base/unix/native/libnio/ch/DatagramDispatcher.c']
 commands=[];units=[];names=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 for original in files:
  text=original.read_text();found=re.findall(r'Java_sun_nio_ch_\w+(?=\()',text);assert found
  if original.name=='DatagramChannelImpl.c':
   needle='    jint n;\n\n    if (len > MAX_PACKET_LEN)'
   # send0's raw sockaddr is encoded by Java and has a BSD length byte of0.
   start=text.index('Java_sun_nio_ch_DatagramChannelImpl_send0(')
   prefix=text[:start];body=text[start:];assert body.count(needle)==1
   body=body.replace(needle,'    jint n;\n    SOCKETADDRESS target;\n    if (targetAddressLen != sizeof(struct sockaddr_in) && targetAddressLen != sizeof(struct sockaddr_in6)) {\n        JNU_ThrowByName(env,"java/net/SocketException","Invalid native datagram address size"); return IOS_THROWN;\n    }\n    memset(&target,0,sizeof(target)); memcpy(&target,sa,targetAddressLen);\n    target.sa.sa_len=(unsigned char)targetAddressLen;sa=&target;\n\n    if (len > MAX_PACKET_LEN)')
   body=body.replace('    rv = connect(fd, &sa.sa, len);','    sa.sa.sa_len=(unsigned char)len;\n    rv = connect(fd, &sa.sa, len);')
   prefix=prefix.replace('    rv = connect(fd, &sa.sa, len);','    sa.sa.sa_len=(unsigned char)len;\n    rv = connect(fd, &sa.sa, len);')
   text=prefix+body
  if original.name=='DatagramDispatcher.c':
   # Use the already-validated BSD iovec ABI without the SDK's Linux-padded msghdr.
   text=text.replace('result = recvmsg(fd, &m, 0);','result = readv(fd, iov, len);').replace('result = sendmsg(fd, &m, 0);','result = writev(fd, iov, len);')
  source=out/original.name;source.write_text(text);obj=out/(source.stem+'.o');c=list(cmd);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-'+source.stem);units.append(dict(source=bind(source),original=bind(original),object=bind(obj)));names+=found
 # Include all multicast Net methods missing from the actual current table.
 parent=json.loads((ROOT/'artifacts/minecraft-c1-build-1.71-v1.json').read_text());table=Path(parent['outputDirectory'])/'zero-builtin-table.cpp';existing=set(re.findall(r'\{"([^\"]+)"',table.read_text()))
 net=SRC/'src/java.base/unix/native/libnio/ch/Net.c';full=net.read_text();methods=['setInterface4','getInterface4','setInterface6','getInterface6','joinOrDrop4','blockOrUnblock4','joinOrDrop6','blockOrUnblock6','canIPv6SocketJoinIPv4Group0','canJoin6WithIPv4Group0','canUseIPv6OptionsWithIPv4LocalAddress0']
 header=full.split('*/',1)[0]+'*/\n';text=header+'\n#include <string.h>\n#include <netinet/in.h>\n#include "jni.h"\n#include "jni_util.h"\n#include "jlong.h"\n#include "net_util.h"\n#include "nio.h"\n#include "nio_util.h"\n#include "sun_nio_ch_Net.h"\n'
 text+='#define COPY_INET6_ADDRESS(env, source, target) (*env)->GetByteArrayRegion(env, source, 0, 16, target)\n'
 text+=ex.extract_function(full,'static jint handleSocketErrorWithMessage(')+'\n'
 helper=ex.extract_function(full,'static void initGroupSourceReq(')
 helper=helper.replace('    struct sockaddr_in6* sin6;','    struct sockaddr_in6* sin6;\n    memset(req,0,sizeof(*req));')
 helper=helper.replace('    sin6->sin6_family = AF_INET6;','    sin6->sin6_family = AF_INET6;\n    sin6->sin6_len = sizeof(*sin6);')
 text+=helper+'\n'
 for method in methods:
  name='Java_sun_nio_ch_Net_'+method
  if name in existing or name+'('not in full:continue
  body=ex.extract_function(full,name+'(');m=re.search(r'JNIEXPORT (\w+) JNICALL\s*\n'+name,full);assert m,name
  text+='JNIEXPORT '+m[1]+' JNICALL\n'+body+'\n';names.append(name)
 source=out/'multicast.c';source.write_text(text);obj=out/'multicast.o';c=list(cmd);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);run(c,'compile-multicast');units.append(dict(source=bind(source),original=bind(net),object=bind(obj)))
 assert not set(names)&existing
 archive=out/'libnio-lan-orbis.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[r['object']['path']for r in units]],'archive-datagram-multicast')
 report=dict(schema=1,status='pinned_JDK_datagram_address_and_multicast_closure_compiled',outputDirectory=str(out),archive=bind(archive),units=units,nativeBindings=sorted(names),baselineTable=bind(table),commands=commands,sourceBuilder=bind(__file__),bsdSockaddrLengthSetForSend=True,ipv6AvailabilityChanged=False,consoleTested=False)
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),bindings=len(names))))
if __name__=='__main__':main()
