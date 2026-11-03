"""AliLauncher — created and maintained by AliHashemYT.

Compile genuine Java25 IPv4/HTTP socket JNI. Never reuse Java17 VM objects.
Derived upstream bodies retain their notices in the private build directory.
"""
import hashlib,importlib.util,json,re,sys,tarfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

NET_METHODS=['initIDs','isIPv6Available0','isReusePortAvailable0','isExclusiveBindAvailable','shouldShutdownWriteBeforeClose0','shouldSetBothIPv4AndIPv6Options0','canIPv6SocketJoinIPv4Group0','canJoin6WithIPv4Group0','canUseIPv6OptionsWithIPv4LocalAddress0','socket0','bind0','listen','connect0','accept','localPort','localInetAddress','remotePort','remoteInetAddress','shutdown','getIntOption0','setIntOption0','poll','pollConnect','available','sendOOB','pollinValue','polloutValue','pollerrValue','pollhupValue','pollnvalValue','pollconnValue']

def main():
    out=output('minecraft263-net245');commands=[];units=[];upstream=[]
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text());headers=Path(image['directory'])/'native-headers'
    channels=json.loads((ROOT/'artifacts/java25-game-channels-v1.json').read_text());config=Path(channels['outputDirectory'])/'include'
    spec=importlib.util.spec_from_file_location('extract245',ROOT/'native/openjdk/prepare-source.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    share=SOURCE/'src/java.base/share/native/libnet';unix=SOURCE/'src/java.base/unix/native/libnet';nio=SOURCE/'src/java.base/unix/native/libnio/ch'
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-DDONT_ENABLE_IPV6=1','-DLIBRARY_NAME=net','-DFIONREAD=0x4004667fUL','-isysroot',SDK,'-isystem',SDK/'include']
    for p in [config,headers,ROOT/'native/nio-tcp-v1',ROOT/'native/nio-selector-v1',ROOT/'native/ps4',*[SOURCE/p for p in ['src/java.base/share/native/include','src/java.base/unix/native/include','src/hotspot/share/include','src/hotspot/os/posix/include','src/java.base/share/native/libjava','src/java.base/unix/native/libjava','src/java.base/share/native/libnet','src/java.base/unix/native/libnet','src/java.base/share/native/libnio/ch','src/java.base/unix/native/libnio/ch']]]:flags+=['-I',p]
    def compile(src,text=None):
        original=bind(src);upstream.append(original)
        if text is not None:dest=out/src.name;dest.write_text(text,encoding='utf8');src=dest
        obj=out/(src.stem+'.o');c=run([LLVM/'clang.exe',*flags,'-c',src,'-o',obj],out,'compile-'+src.stem,120);commands.append(c);assert not c['exitCode'],c['log']['path'];units.append(dict(source=bind(src),upstream=original,object=bind(obj)))
    # Full upstream utilities supply shared IDs, address conversion and options.
    text=(share/'net_util.c').read_text(encoding='utf8');text='#define JNI_OnLoad_net ali245_upstream_net_onload\n'+text+'\n#undef JNI_OnLoad_net\nJNIEXPORT jint JNICALL JNI_OnLoad_net(JavaVM*vm,void*r){JNIEnv*e=NULL;if(!vm||(*vm)->GetEnv(vm,(void**)&e,JNI_VERSION_1_8)!=JNI_OK||!e)return JNI_ERR;jint v=ali245_upstream_net_onload(vm,r);return v==JNI_VERSION_1_2&&!(*e)->ExceptionCheck(e)?JNI_VERSION_1_8:JNI_ERR;}\n';compile(share/'net_util.c',text)
    text=(unix/'net_util_md.c').read_text(encoding='utf8')
    for a,b in [('sa->sa4.sin_family = AF_INET;','sa->sa4.sin_family = AF_INET;\n        sa->sa4.sin_len = sizeof(struct sockaddr_in);'),('sa->sa6.sin6_family = AF_INET6;','sa->sa6.sin6_family = AF_INET6;\n        sa->sa6.sin6_len = sizeof(struct sockaddr_in6);')]:assert text.count(a)==1;text=text.replace(a,b)
    compile(unix/'net_util_md.c',text)
    for name in ['InetAddress','Inet4Address','Inet6Address']:compile(share/(name+'.c'))
    def notice(p):return p.read_text(encoding='utf8').split('*/',1)[0]+'*/\n'
    def pick(p,s):return h.extract_function(p.read_text(encoding='utf8'),s)
    p=unix/'Inet4AddressImpl.c';text=notice(p)+'#include "net_util.h"\n#include <unistd.h>\n#include <stdlib.h>\n#include <string.h>\n#include "java_net_Inet4AddressImpl.h"\n#include "java_net_spi_InetAddressResolver_LookupPolicy.h"\n'
    for name,typ in [('getLocalHostName','jstring'),('lookupAllHostAddr','jobjectArray'),('getHostByAddr','jstring')]:text+='JNIEXPORT '+typ+' JNICALL\n'+pick(p,'Java_java_net_Inet4AddressImpl_'+name+'(')+'\n'
    compile(p,text)
    p=nio/'Net.c';text=notice(p)+'''#include <poll.h>
#include <sys/ioctl.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <string.h>
#include <unistd.h>
#include <limits.h>
#include "jni.h"
#include "jni_util.h"
#include "jvm.h"
#include "jlong.h"
#include "nio.h"
#include "nio_util.h"
#include "net_util.h"
#include "sun_nio_ch_Net.h"
#include "socket_abi.h"
static jclass isa_class;
static jmethodID isa_ctorID;
'''
    for sig in ['static jint handleSocketErrorWithMessage(', 'jint handleSocketError(']:text+=pick(p,sig)+'\n'
    header=(headers/'sun_nio_ch_Net.h').read_text();prototypes={n:(t,s,a) for n,t,s,a in re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*\S+\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',header)}
    for name in NET_METHODS:
        typ,symbol,args=prototypes[name];body=pick(p,symbol+'(')
        if name=='poll':body=body.replace('struct pollfd pfd;','struct pollfd pfd = {0};')
        if name=='accept':
            anchor='    setfdval(env, newfdo, newfd);\n';assert body.count(anchor)==1;body=body.replace(anchor,'')
            body=body.replace('    CHECK_NULL_RETURN(remote_ia, IOS_THROWN);','    if (remote_ia == NULL) goto failed;').replace('    CHECK_NULL_RETURN(isa, IOS_THROWN);','    if (isa == NULL) goto failed;')
            anchor='    (*env)->SetObjectArrayElement(env, isaa, 0, isa);';assert body.count(anchor)==1
            body=body.replace(anchor,anchor+'\n    if ((*env)->ExceptionCheck(env)) goto failed;\n    setfdval(env, newfdo, newfd);\n    if ((*env)->ExceptionCheck(env)) goto failed;')
            anchor='    return 1;\n}';assert body.count(anchor)==1;body=body.replace(anchor,'    return 1;\nfailed:\n    { int saved = errno; close(newfd); errno = saved; }\n    return IOS_THROWN;\n}')
        text+='JNIEXPORT '+typ+' JNICALL\n'+body+'\n'
    compile(p,text)
    for p in [nio/'SocketDispatcher.c',SOURCE/'src/java.base/share/native/libnio/ch/NativeSocketAddress.c',nio/'PollSelectorImpl.c']:compile(p)
    p=SOURCE/'src/java.base/bsd/native/libnio/ch/KQueue.c';compile(p,p.read_text(encoding='utf8').replace('#include <sys/event.h>','#include "orbis_event.h"'))
    archive=out/'libjava25-network245.a';c=run([LLVM/'llvm-ar.exe','rcs',archive,*[r['object']['path'] for r in units]],out,'archive-real-Java25-network',120);commands.append(c);assert not c['exitCode']
    c=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',archive],out,'network-export-inventory');commands.append(c);assert not c['exitCode'];names=sorted({l.split()[0] for l in Path(c['log']['path']).read_text().splitlines() if len(l.split())>=3 and l.split()[1]=='T' and l.split()[0].startswith(('Java_','JNI_OnLoad_'))})
    assert 'Java_java_net_InetAddress_init' in names and 'Java_sun_nio_ch_Net_socket0' in names
    archivePin=bind(ROOT/'.deps/jdk25-src.tar.gz');assert archivePin['sha256']=='147b6e397d87342087210785d462201f51760f51d2145e3a5d635ff2bf27815f'
    with tarfile.open(archivePin['path'],'r:gz') as tar:
        members={m.name.split('/',1)[-1]:m for m in tar.getmembers() if m.isfile()}
        for row in upstream:
            relative=Path(row['path']).relative_to(SOURCE).as_posix();data=tar.extractfile(members[relative]).read();assert data.replace(b'\r\n',b'\n')==Path(row['path']).read_bytes().replace(b'\r\n',b'\n')
    report('minecraft263-network-components-v245.json',dict(schema=1,status='Java25_real_network_JNI_compiled_not_console_verified',directory=str(out),archive=bind(archive),symbols=names,units=units,upstream=upstream,commands=commands,generatedHeaders=[bind(p) for p in headers.glob('*.h') if p.name.startswith(('java_net_Inet','sun_nio_ch_Net','sun_nio_ch_Socket','sun_nio_ch_Poll','sun_nio_ch_KQueue'))],upstreamPin='2ec605459248a1a1414271800a5af2431cd2dabe',sourceArchive=archivePin,allUpstreamBodiesMatchedPinnedArchive=True,ipv6Policy='genuine DONT_ENABLE_IPV6 branch',ps4SocketLengthBytesSet=True,acceptDescriptorFailureCleanup=True,tlsValidationDisabled=False,java17VmObjectsReused=False,physicalPs4Tested=False))
if __name__=='__main__':main()
