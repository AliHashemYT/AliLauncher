"""Execute the actual JNI bodies at an injected BSD socket boundary on PC."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util, json, os, re, subprocess, zipfile
from lan_build import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'; SDK=ROOT/'.deps/openorbis-0.5.4/include'
def main():
    target=ROOT/'artifacts/lan-native-reference-1.75-v2.json'; assert not target.exists()
    bp=ROOT/'artifacts/lan-native-build-1.75-v3.json'; b=json.loads(bp.read_text())
    out=Path('D:/PS4-Java-Builds/lan-reference-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    spec=importlib.util.spec_from_file_location('extract',ROOT/'native/openjdk/prepare-source.py'); ex=importlib.util.module_from_spec(spec); spec.loader.exec_module(ex)
    texts={n:(SDK/n).read_text() for n in ['sys/socket.h','netinet/in.h','bits/socket.h','bits/errno.h','sys/uio.h','bits/alltypes.h']}
    header='#pragma once\n#include <jni.h>\n#include <stdint.h>\n#include <stddef.h>\n#include <string.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <errno.h>\ntypedef unsigned socklen_t;typedef unsigned char sa_family_t;typedef uint16_t in_port_t;typedef uint32_t in_addr_t;\n'
    for file,sig in [('sys/socket.h','struct sockaddr {'),('netinet/in.h','struct in_addr {'),('netinet/in.h','struct sockaddr_in {'),('netinet/in.h','struct in6_addr {'),('netinet/in.h','struct sockaddr_in6 {'),('sys/socket.h','struct sockaddr_storage {'),('sys/uio.h','struct iovec {'),('sys/socket.h','struct msghdr {'),('netinet/in.h','struct ip_mreq {'),('netinet/in.h','struct ip_mreq_source {'),('netinet/in.h','struct ipv6_mreq {'),('netinet/in.h','struct group_source_req {')]:
        raw=next((t for t in [texts[file],*texts.values()] if sig in t),None); assert raw,sig
        header+=ex.extract_function(raw,sig)+';\n'
    header+='typedef union {struct sockaddr sa;struct sockaddr_in sa4;struct sockaddr_in6 sa6;} SOCKETADDRESS;\n'
    # Exact public target constants; do not silently borrow Winsock values.
    for raw in texts.values():
        for m in re.finditer(r'^#\s*define\s+([A-Z][A-Z0-9_]*)\s+(-?(?:0x[0-9a-fA-F]+|[0-9]+))\b',raw,re.M):
            n,v=m[1],m[2]
            if n.startswith(('PF_','IP_','IPV6_','IPPROTO_','MCAST_')) or n in ['EAGAIN','EINTR','ECONNREFUSED','EADDRNOTAVAIL','EPROTO','ETIMEDOUT','ENOTCONN','EHOSTUNREACH','EADDRINUSE','EACCES','EINVAL','ENOPROTOOPT']:
                header+='#undef '+n+'\n#define '+n+' '+v+'\n'
    header+='#define IPV6_ADD_MEMBERSHIP IPV6_JOIN_GROUP\n#define IPV6_DROP_MEMBERSHIP IPV6_LEAVE_GROUP\n'
    header+='''
#define AF_INET PF_INET
#define AF_INET6 PF_INET6
#undef EWOULDBLOCK
#define EWOULDBLOCK EAGAIN
#define IOV_MAX 1024
#define MAX_PACKET_LEN 65536
#define IOS_UNAVAILABLE -2
#define IOS_INTERRUPTED -3
#define IOS_UNSUPPORTED -4
#define IOS_THROWN -5
#define JNU_JAVANETPKG "java/net/"
#define jlong_to_ptr(x) ((void*)(intptr_t)(x))
#define ptr_to_jlong(x) ((jlong)(intptr_t)(x))
#define COPY_INET6_ADDRESS(env,source,target) (*(env))->GetByteArrayRegion(env,source,0,16,target)
extern jint fdval(JNIEnv*,jobject);
extern jint handleSocketError(JNIEnv*,jint);
extern jint convertReturnVal(JNIEnv*,jint,jboolean);
extern jlong convertLongReturnVal(JNIEnv*,jlong,jboolean);
extern void JNU_ThrowByName(JNIEnv*,const char*,const char*);
extern void JNU_ThrowByNameWithLastError(JNIEnv*,const char*,const char*);
extern void JNU_ThrowByNameWithMessageAndLastError(JNIEnv*,const char*,const char*);
extern long long ref_readv(int,const struct iovec*,int);
extern long long ref_writev(int,const struct iovec*,int);
#define readv ref_readv
#define writev ref_writev
extern int ref_connect(int,const struct sockaddr*,socklen_t);
extern int ref_recvfrom(int,void*,size_t,int,struct sockaddr*,socklen_t*);
extern int ref_sendto(int,const void*,size_t,int,const struct sockaddr*,socklen_t);
extern int ref_recv(int,void*,size_t,int);
extern int ref_send(int,const void*,size_t,int);
extern long long ref_recvmsg(int,struct msghdr*,int);
extern long long ref_sendmsg(int,const struct msghdr*,int);
extern int ref_setsockopt(int,int,int,const void*,socklen_t);
extern int ref_getsockopt(int,int,int,void*,socklen_t*);
extern uint32_t ref_swap32(uint32_t);
#define connect ref_connect
#define recvfrom ref_recvfrom
#define sendto ref_sendto
#define recv ref_recv
#define send ref_send
#define recvmsg ref_recvmsg
#define sendmsg ref_sendmsg
#define setsockopt ref_setsockopt
#define getsockopt ref_getsockopt
#define htonl ref_swap32
#define ntohl ref_swap32
'''
    (out/'reference.h').write_text(header)
    units=[]; declarations=[]; bodies=[]
    for u in b['units']:
        p=Path(u['source']['path']); assert bind(p)==u['source']; code=p.read_text()
        # Includes alone change at the host seam; retained function bodies are byte identical.
        code=re.sub(r'^\s*#include[^\n]*','',code,flags=re.M)
        dst=out/p.name; dst.write_text('#include "reference.h"\n'+code); units.append(dst)
        for name in re.findall(r'Java_sun_nio_ch_\w+(?=\()',code):
            body=ex.extract_function(code,name+'('); ret=re.search(r'JNIEXPORT\s+(\w+)\s+JNICALL\s*'+name,code)[1]
            declarations.append('JNIEXPORT '+ret+' JNICALL '+body.split('{',1)[0].strip()+';')
            bodies.append(dict(symbol=name,sha256=__import__('hashlib').sha256(body.encode()).hexdigest()))
    (out/'declarations.h').write_text('\n'.join(declarations))
    fixture=HERE/'lan_fixture.c'; commands=[]; env=dict(os.environ); env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,label):
        c=list(map(str,c)); p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120); log=out/(label+'.log'); log.write_text(p.stdout+p.stderr); commands.append(dict(command=c,exitCode=p.returncode,log=bind(log))); assert not p.returncode,str(log); return p.stdout
    objs=[]
    for p in [*units,fixture]:
        obj=out/(p.stem+'.o'); run([LLVM/'clang.exe','-std=c11','-O2','-D_ALLBSD_SOURCE=1','-I',out,'-I',JDK/'include','-I',JDK/'include/win32','-c',p,'-o',obj],'compile-'+p.stem); objs.append(obj)
    exe=out/'lan-reference.exe'; run([LLVM/'clang.exe',*objs,'-static','-o',exe],'link'); execution=run([exe],'execute'); assert 'LAN_REFERENCE_PASS' in execution
    # Bind the declarations to the exact source-built Java classes actually packaged.
    image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text()); jmod=Path(image['outputDirectory'])/'jmods/java.base.jmod'
    javap=[]
    with zipfile.ZipFile(jmod) as z:
        for clazz in ['NativeSocketAddress','DatagramChannelImpl','DatagramDispatcher','Net']:
            p=out/(clazz+'.class'); p.write_bytes(z.read('classes/sun/nio/ch/'+clazz+'.class')); text=run([JDK/'bin/javap.exe','-p','-s',p],'javap-'+clazz); javap.append(bind(p))
            for name in b['nativeBindings']:
                prefix='Java_sun_nio_ch_'+clazz+'_'
                if name.startswith(prefix): assert re.search(r'\bnative\b[^\n]*\b'+name.removeprefix(prefix)+r'\(',text),name
    result=dict(schema=1,status='actual_datagram_multicast_JNI_bodies_passed_at_injected_BSD_boundary',build=bind(bp),outputDirectory=str(out),execution=execution.strip(),productionBodies=bodies,sourceBuiltClasses=javap,fixture=bind(fixture),commands=commands,hostSocketUsed=False,actualPs4NetworkTested=False,exceptionHelperInjected=True,consoleTested=False,scope='Actual body execution validates target layouts, address lengths, payload/error/retry behavior and multicast options. OS calls and JNI exception helpers are injected; native LAN advertising and peer joining require physical-console tests.')
    target.write_text(json.dumps(result,indent=2)+'\n'); print(execution.strip()); print(str(target))
if __name__=='__main__': main()
