"""Compile source-target Java and exercise real host and controlled JNI paths."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/network-prerequisites-reference-v4.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/network-prerequisites-reference-v4')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]

    def bind(p,row=None):
        r=binding(p)
        if row:assert r==row,str(p)
        if r['path'] in inputs:assert inputs[r['path']]==r
        inputs[r['path']]=r;return r
    for p in [__file__,HERE/'NetworkPrerequisitesProbe.java',HERE/'session.cpp',HERE/'random_device.hpp']:bind(p)
    previous_path=ROOT/'artifacts/network-prerequisites-reference-v3.json';bind(previous_path);previous=json.loads(previous_path.read_text())
    bind(HERE/'native_net.hpp');bind(HERE/'source-delta.json')
    for p in (ROOT/'native/dns-policy-v1/app_dns.cpp',ROOT/'native/dns-policy-v1/app_dns.h',ROOT/'native/dns-policy-v1/host/netdb.h',ROOT/'artifacts/application-dns-policy-reference-v1.json',ROOT/'artifacts/router-dns-reference-v1.json'):bind(p)
    image_path=ROOT/'artifacts/java-zipfs-image-v2.json';bind(image_path);image=json.loads(image_path.read_text());jmods=Path(image['outputDirectory'])/'jmods'
    for p in jmods.glob('*.jmod'):bind(p)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,n,code=0):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(n+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=code,log=bind(log)));assert p.returncode==code,str(log);return p.stdout,p.stderr
    classes=out/'classes';compile=[JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-d',classes]
    run([*compile,HERE/'NetworkPrerequisitesProbe.java'],'compile-target-fixture');jar=out/'ps4-network-prerequisites.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-fixture');bind(jar)
    options=['-Xms8m','-Xmx128m','--limit-modules','java.base','-Djava.net.preferIPv4Stack=true']
    text,_=run([JDK/'bin/java.exe',*options,'-cp',jar,'NetworkPrerequisitesProbe','dns'],'actual-host-dns');assert 'NETWORK_PREREQUISITE_RESULT dns 8' in text
    # Windows does not provide SUN NativePRNGNonBlocking. Record the actual
    # unsupported result; never substitute WindowsPRNG/default seeding.
    _,error=run([JDK/'bin/java.exe',*options,'-cp',jar,'NetworkPrerequisitesProbe','entropy'],'host-nativeprng-unavailable',code=1);assert 'NoSuchAlgorithmException' in error
    sdk_headers=out/'sdk-headers';sdk=ROOT/'.deps/openorbis-0.5.4/include'
    for name in ('orbis/Net.h','orbis/_types/net.h','orbis/Sysmodule.h','orbis/_types/sysmodule.h'):
        source=sdk/name;bind(source);destination=sdk_headers/name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(source.read_bytes());bind(destination)
    shim=out/'shim.hpp';shim.write_text(r'''#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stddef.h>
#ifndef O_NONBLOCK
#define O_NONBLOCK 4 // Target flag in controlled Windows-only I/O shim.
#endif
extern "C" int ps4java_ref_open(const char*,int,...);
extern "C" ssize_t ps4java_ref_read(int,void*,size_t);
extern "C" int ps4java_ref_close(int);
#define open ps4java_ref_open
#define read ps4java_ref_read
#define close ps4java_ref_close
''');bind(shim)
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#undef open
#undef read
#undef close
#include <jni.h>
#include <orbis/Net.h>
#include <orbis/Sysmodule.h>
#include <netdb.h>
#include "app_dns.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern "C" int ps4java_gpu_java_network_prerequisites(JNIEnv*,void(*)(const char*));
extern "C" void ps4java_gpu_java_network_prerequisites_json(FILE*);
static int mode=0,opened=0,closed=0,reads=0;static int stages=0;
static int net_inits=0,net_pools=0,net_releases=0,net_modules=0;
extern "C" int32_t __wrap_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t);
extern "C" int __wrap_getaddrinfo(const char*,const char*,const addrinfo*,addrinfo**);
extern "C" int32_t __real_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t){abort();}
extern "C" int __real_getaddrinfo(const char* name,const char*,const addrinfo*,addrinfo**){
 if(strcmp(name,"piston-meta.mojang.com"))abort();
 OrbisNetDnsInfo info={};if(__wrap_sceNetGetDnsInfo(&info,0)!=1)abort();
 const unsigned char expected[4]={192,168,1,1};if(memcmp(&info.primary_dns,expected,4))abort();return 0;}

extern "C" uint32_t sceSysmoduleLoadModuleInternal(enum OrbisSysModuleInternal id){
 if(id!=ORBIS_SYSMODULE_INTERNAL_NET||net_modules||net_inits||net_pools)abort();
 ++net_modules;return mode==15?static_cast<uint32_t>(-9876):mode==16?1U:0U;}

extern "C" int32_t sceNetInit(){if(net_modules!=1||mode==15||mode==16)abort();++net_inits;return mode==10?-1234:mode==13?5:0;}
extern "C" int32_t sceNetPoolCreate(const char* name,int32_t size,int32_t flags){
 ++net_pools;if(strcmp(name,"ps4java-dns")||size!=262144||flags)abort();
 return mode==11?-4321:mode==12?0:mode==14?2147483647:77;}
extern "C" void sceNetPoolDestroy(int32_t id){++net_releases;if(id!=(mode==12?0:mode==14?2147483647:77))abort();}

extern "C" int ps4java_ref_open(const char* path,int flags,...){
 if(strcmp(path,"/dev/urandom") || !(flags&O_NONBLOCK))abort();
 ++opened;if(mode==0)return ::open(path,flags&~O_NONBLOCK);if(mode==2){errno=EACCES;return -1;}return 42;}
extern "C" ssize_t ps4java_ref_read(int fd,void* p,size_t n){
 if(mode==0)return ::read(fd,p,n);if(fd!=42||n>64)abort();++reads;
 if(mode==3){errno=EAGAIN;return -1;}if(mode==4){errno=EINTR;return -1;}if(mode==5)return 0;
 if(mode==6)return static_cast<ssize_t>(n+1);
 if(mode!=9)memset(p,0x6c,n);
 if(mode==8)static_cast<unsigned char*>(p)[n]=0;
 return static_cast<ssize_t>(n);}
extern "C" int ps4java_ref_close(int fd){++closed;if(mode==0)return ::close(fd);if(fd!=42)abort();if(mode==7){errno=EIO;return -1;}return 0;}
static void stage(const char* name){++stages;printf("NETWORK_STAGE %s\n",name);if(!strcmp(name,"Java DNS invoke")&&__wrap_getaddrinfo("piston-meta.mojang.com",nullptr,nullptr,nullptr))abort();}
extern "C" JNIEXPORT jstring JNICALL Java_NetworkSessionReference_run(JNIEnv* env,jclass,jint which){
 mode=which;int code=ps4java_gpu_java_network_prerequisites(env,stage),repeat=ps4java_gpu_java_network_prerequisites(env,stage);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"code\":%d,\"repeat\":%d,\"stages\":%d,\"opens\":%d,\"closes\":%d",code,repeat,stages,opened,closed);ps4java_gpu_java_network_prerequisites_json(f);fputs("}",f);fflush(f);long n=ftell(f);if(n<0||n>=2048)abort();rewind(f);char b[2048]={};if(fread(b,1,n,f)!=static_cast<size_t>(n))abort();fclose(f);return env->NewStringUTF(b);}
''');bind(wrapper)
    dll=out/'network-prerequisites.dll';run([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32','-I',sdk_headers,'-I',ROOT/'native/dns-policy-v1','-I',ROOT/'native/dns-policy-v1/host','-include',shim,HERE/'session.cpp',ROOT/'native/dns-policy-v1/app_dns.cpp',wrapper,'-o',dll],'compile-production-session');bind(dll)
    driver=out/'NetworkSessionReference.java';driver.write_text('public class NetworkSessionReference {static native String run(int mode);public static void main(String[] a){System.load(a[0]);System.out.println("NETWORK_SESSION_RESULT "+run(Integer.parseInt(a[1])));}}');bind(driver);run([JDK/'bin/javac.exe','-d',out/'driver',driver],'compile-driver')
    def execute(name,cp,mode):
        text,_=run([JDK/'bin/java.exe',*options,'-cp',str(out/'driver')+os.pathsep+str(cp),'NetworkSessionReference',dll,str(mode)],name);assert 'secret-must-not-appear' not in text
        value=json.loads(next(x.removeprefix('NETWORK_SESSION_RESULT ') for x in text.splitlines() if x.startswith('NETWORK_SESSION_RESULT ')));s=value['networkPrerequisites'];assert value['repeat']!=0 and s['localFramePushed'] and s['localFramePopped'];return dict(name=name,result=value)
    actual=execute('actual-host-diagnostic',jar,0);v=actual['result']['networkPrerequisites'];assert v['dns']['code']==0 and v['dns']['result']==8 and v['nativePrng']['code']!=0 and v['nativePrng']['exceptionType']=='java.security.NoSuchAlgorithmException' and v['randomDevice']['code']!=0 and actual['result']['code']!=0
    cases=[actual];controlled=out/'controlled';controlled.mkdir();src=controlled/'NetworkPrerequisitesProbe.java';src.write_text('public class NetworkPrerequisitesProbe {public static int dns(){return 8;}public static int entropy(){return 12;}}');bind(src);run([JDK/'bin/javac.exe','-d',controlled,src],'compile-controlled-methods')
    for mode in range(1,10):
        case=execute('controlled-io-'+str(mode),controlled,mode);v=case['result'];s=v['networkPrerequisites'];device=s['randomDevice'];assert s['dns']['code']==s['nativePrng']['code']==0 and s['dns']['result']==8 and s['nativePrng']['result']==12
        if mode==1:assert v['code']==s['code']==device['code']==0 and device['bytes']==64 and device['guards'] and device['changed']
        else:assert v['code']==s['code']!=0 and device['code']!=0
        assert v['opens']==1 and v['closes']==(0 if mode==2 else 1)
        if mode==4:assert device['reads']==8
        if mode==8:assert not device['guards']
        if mode==9:assert not device['changed']
        cases.append(case)
    for name,dns,entropy in [('dns-fails','throw new IllegalStateException("secret-must-not-appear");','return 12;'),('entropy-fails','return 8;','throw new UnsupportedOperationException("secret-must-not-appear");'),('wrong-count','return 7;','return 11;')]:
        folder=out/name;folder.mkdir();src=folder/'NetworkPrerequisitesProbe.java';src.write_text('public class NetworkPrerequisitesProbe {public static int dns(){'+dns+'}public static int entropy(){'+entropy+'}}');bind(src);run([JDK/'bin/javac.exe','-d',folder,src],'compile-'+name);case=execute(name,folder,1);s=case['result']['networkPrerequisites'];assert s['code']!=0 and s['dns']['returned'] and s['nativePrng']['returned'];cases.append(case)
    missing=out/'missing';missing.mkdir();case=execute('missing-class',missing,1);assert not case['result']['networkPrerequisites']['dns']['invoked'];cases.append(case)
    for mode in (10,11,12,13,14):
        case=execute('native-setup-'+str(mode),controlled,mode);v=case['result']['networkPrerequisites'];n=v['nativeNet']
        assert n['initInvoked'] and n['initReturned'] and v['nativePrng']['result']==12 and v['nativePrng']['returned']
        if mode in (10,13):
            assert n['code']!=0 and n['initCode']!=0 and not n['poolCreateInvoked'] and not n['poolCreateReturned'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        elif mode==11:
            assert n['code']!=0 and n['poolId']==-4321 and n['poolCreateInvoked'] and n['poolCreateReturned'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        else:
            assert n['code']==n['initCode']==0 and n['poolId']==(0 if mode==12 else 2147483647) and n['poolReleaseIssued'] and v['dns']['result']==8 and v['code']==0
        cases.append(case)
    for mode in (15,16):
        case=execute('native-module-'+str(mode),controlled,mode);v=case['result']['networkPrerequisites'];n=v['nativeNet']
        assert n['moduleLoadInvoked'] and n['moduleLoadReturned'] and n['moduleCode']==(-9876 if mode==15 else 1)
        assert n['code']!=0 and not n['initInvoked'] and not n['initReturned'] and not n['poolCreateInvoked'] and not n['poolReleaseIssued'] and not v['dns']['invoked']
        assert v['nativePrng']['returned'] and v['nativePrng']['result']==12
        cases.append(case)
    for case in cases:
        n=case['result']['networkPrerequisites']['nativeNet']
        if case['name'] not in ('missing-class','native-setup-10','native-setup-11','native-setup-13','native-module-15','native-module-16'):
            assert n['code']==n['initCode']==0 and n['initInvoked'] and n['initReturned'] and n['poolCreateInvoked'] and n['poolCreateReturned'] and n['poolReleaseIssued']
    assert binding(jar)['sha256']==previous['probeJar']['sha256'] and binding(jar)['bytes']==previous['probeJar']['bytes']
    for row in list(inputs.values()):assert binding(row['path'])==row,row['path']
    value=dict(schema=1,status='compiled_target_network_prerequisites_and_checked_host_jni',recordedAtUtc=datetime.now(timezone.utc).isoformat(),outputDirectory=str(out),probeJar=bind(previous['probeJar']['path'],previous['probeJar']),reproducedProbeJar=bind(jar),nativeNetworkSource=bind(HERE/'native_net.hpp'),sourceDelta=bind(HERE/'source-delta.json'),previousReference=bind(previous_path),nativeNetworkPoolBytes=262144,nativeNetworkStartupInjected=True,dnsPolicySource=bind(ROOT/'native/dns-policy-v1/app_dns.cpp'),dnsPolicyHeader=bind(ROOT/'native/dns-policy-v1/app_dns.h'),dnsPolicyReference=bind(ROOT/'artifacts/application-dns-policy-reference-v1.json'),routerObservation=bind(ROOT/'artifacts/router-dns-reference-v1.json'),selectedDnsServers=['192.168.1.1'],hostTargetDnsCallsInjected=True,hostRealDnsUsesTargetPolicy=False,consoleSystemDnsChanged=False,nativeNetworkModuleLoadInjected=True,moduleId=0x8000001c,nonzeroModulePreventsNetAndDns=True,nonzeroInitPreventsDns=True,poolDestroyReturnType='void',nativeNetTermCalled=False,source=bind(HERE/'NetworkPrerequisitesProbe.java'),sessionSource=bind(HERE/'session.cpp'),randomDeviceSource=bind(HERE/'random_device.hpp'),sourceImage=bind(image_path),expectedDnsChecks=8,expectedNativePrngChecks=12,nativeRandomBytes=64,dnsHostname='piston-meta.mojang.com',nativeRandomPath='/dev/urandom',javaRandomAlgorithm='NativePRNGNonBlocking',javaRandomProvider='SUN',fallbackRandomAllowed=False,cases=cases,caseCount=len(cases),hostRealDnsPassed=True,hostActualNativePrngUnavailable=True,controlledIoInjected=True,controlledJavaMethodsInjected=True,cryptographicEntropyStrengthEstablished=False,tlsTested=False,consoleTested=False,fullHardwareReceiptConstructed=False,credentialsUsed=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Source-target compilation, real Windows DNS/explicit unavailable Unix provider, production JNI and nonblocking random-device helper with controlled I/O and Java failure cases. Supplied component results are not complete hardware evidence. No TLS, entropy-strength or account/game claim; no random output or exception messages logged.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],cases=len(cases),report=str(target))))
if __name__=='__main__':main()
