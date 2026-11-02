"""Compile pinned OpenJDK address initialization and IPv4 resolver bodies.

Uses the existing net initializer's explicit DONT_ENABLE_IPV6 policy. No socket
transport, reachability, interface enumeration or TLS implementation is added.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, importlib.util, json, os, re, subprocess
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd'; SDK=ROOT/'.deps/openorbis-0.5.4'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
NAMES=['Java_java_net_'+s for s in ('InetAddress_init','Inet4Address_init','Inet6Address_init',
       'InetAddressImplFactory_isIPv6Supported','Inet4AddressImpl_getLocalHostName',
       'Inet4AddressImpl_lookupAllHostAddr','Inet4AddressImpl_getHostByAddr')]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/inet-address-build-v1.json'; assert not target.exists()
    out=Path('D:/PS4-Java-Builds/inet-address-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    inputs={}; commands=[]; functions=[]
    def bind(p,row=None):
        value=binding(p)
        if row: assert value==row,str(p)
        if value['path'] in inputs: assert inputs[value['path']]==value
        inputs[value['path']]=value; return value
    def read(n): p=ROOT/'artifacts'/n; bind(p); return json.loads(p.read_text())
    bind(__file__); image=read('java-xml-image-v1.json'); initializer=read('nio-initializers-build-v1.json')
    assert initializer['ipv6AvailablePolicy']=='upstream DONT_ENABLE_IPV6 branch'
    tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
    blobs={l.split('\t',1)[1]:l.split('\t',1)[0].split()[2] for l in tree.splitlines()}
    def pinned(p):
        p=Path(p).resolve(); raw=p.read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[p.relative_to(SOURCE).as_posix()],str(p)
        return bind(p)
    env=dict(os.environ); env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'): env.pop(k,None)
    def run(c,n):
        c=list(map(str,c)); bind(c[0]); p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(n+'.log'); log.write_text(p.stdout+p.stderr); commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log); return p.stdout
    helper=ROOT/'native/openjdk/prepare-source.py'; bind(helper)
    spec=importlib.util.spec_from_file_location('inet_extract',helper); extract=importlib.util.module_from_spec(spec); spec.loader.exec_module(extract)
    staged=out/'staged'; headers=out/'headers'; java=[]
    for name in ('InetAddress','Inet4Address','Inet6Address','Inet4AddressImpl'):
        src=SOURCE/'src/java.base/share/classes/java/net'/(name+'.java'); pinned(src)
        dst=staged/'java/net'/(name+'.java'); dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(src.read_bytes()); bind(dst); java.append(dst)
    jmods=Path(image['javaBaseJmod']['path']).parent
    for name in ('java.base','java.xml','java.desktop','java.logging','java.management','jdk.unsupported'): bind(jmods/(name+'.jmod'))
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base',
         '--patch-module','java.base='+str(staged),'-implicit:none','-source','17','-target','17','-h',headers,'-d',out/'header-classes',*java], 'generate-source-headers')
    for p in headers.glob('*.h'): bind(p)
    shared=SOURCE/'src/java.base/share/native/libnet'; unix=SOURCE/'src/java.base/unix/native/libnet'
    units=[]
    for name in ('InetAddress','Inet4Address','Inet6Address'):
        src=shared/(name+'.c'); pinned(src); dst=out/src.name; dst.write_bytes(src.read_bytes()); bind(dst); units.append(dst)
    factory=unix/'InetAddressImplFactory.c'; pinned(factory); dst=out/factory.name; dst.write_bytes(factory.read_bytes()); bind(dst); units.append(dst)
    def notice(p): return p.read_text().split('*/',1)[0]+'*/\n'
    def pick(p,s):
        pinned(p); text=extract.extract_function(p.read_text(),s)
        functions.append(dict(source=binding(p),signature=s,bodySha256=hashlib.sha256(text.encode()).hexdigest()))
        return text
    prefix='\n#include "net_util.h"\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n#include <unistd.h>\n'
    src=unix/'Inet4AddressImpl.c'
    text=notice(src)+prefix+'#include "java_net_Inet4AddressImpl.h"\n'
    for name in ('getLocalHostName','lookupAllHostAddr','getHostByAddr'):
        typ='jobjectArray' if name=='lookupAllHostAddr' else 'jstring'
        text+='JNIEXPORT '+typ+' JNICALL\n'+pick(src,'Java_java_net_Inet4AddressImpl_'+name+'(')+'\n'
    dst=out/'inet4_resolver.c'; dst.write_text(text); bind(dst); units.append(dst)
    src=shared/'net_util.c'; text=notice(src)+prefix+'extern jfieldID ia_holderID;\nstatic int initialized = 0;\n'
    for signature in ('JNIEXPORT void JNICALL initInetAddressIDs(JNIEnv *env)',
                      'void setInetAddress_addr(JNIEnv *env, jobject iaObj, int address)',
                      'void setInetAddress_hostName(JNIEnv *env, jobject iaObj, jobject host)'):
        text+=pick(src,signature)+'\n'
    src=unix/'net_util_md.c'; text+=notice(src)+pick(src,'void NET_ThrowUnknownHostExceptionWithGaiError(JNIEnv *env,')+'\n'
    dst=out/'inet_helpers.c'; dst.write_text(text); bind(dst); units.append(dst)
    constants=Path(initializer['outputDirectory'])/'headers'; bind(constants/'classfile_constants.h')
    includes=[headers,constants,ROOT/'native/ps4',*[SOURCE/p for p in (
        'src/java.base/share/native/include','src/java.base/unix/native/include',
        'src/java.base/share/native/libjava','src/java.base/unix/native/libjava',
        'src/hotspot/share/include','src/hotspot/os/posix/include',
        'src/java.base/share/native/libnet','src/java.base/unix/native/libnet')]]
    flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections',
           '-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1',
           '-isysroot',SDK,'-isystem',SDK/'include']
    for p in includes: flags+=['-I',p]
    compiled=[]
    for src in units:
        obj=out/(src.stem+'.o'); run([LLVM/'clang.exe',*flags,'-H','-c',src,'-o',obj],'compile-'+src.stem)
        for l in Path(commands[-1]['log']['path']).read_text().splitlines():
            m=re.fullmatch(r'\.+ (.+)',l)
            if m and Path(m[1]).is_file():
                p=Path(m[1]); pinned(p) if p.is_relative_to(SOURCE) else bind(p)
        compiled.append(dict(source=bind(src),object=bind(obj)))
    archive=out/'libinet-address-orbis-v1.a'; run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in compiled]],'archive'); bind(archive)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'defined-symbols')
    actual=sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M))); assert actual==sorted(NAMES)
    # Compile-time platform ABI is bound, but DNS and kernel behavior still
    # require hardware evidence. This stage deliberately performs no lookup.
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'): pinned(SOURCE/name)
    for row in inputs.values(): assert binding(row['path'])==row
    result=dict(schema=1,status='compiled_pinned_inet_address_and_ipv4_resolver_bodies',sourceCommit=PIN,
        outputDirectory=str(out),archive=bind(archive),units=compiled,nativeBindings=NAMES,bindingCount=7,
        generatedHeaders=[bind(p) for p in headers.glob('*.h')],upstreamFunctions=functions,
        preservedInitializer=bind(ROOT/'artifacts/nio-initializers-build-v1.json'),
        ipv6AvailablePolicy=initializer['ipv6AvailablePolicy'],javaClassesChanged=False,
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Unchanged three OpenJDK address initializer units and factory plus extracted unchanged IPv4 gethostname/getaddrinfo/getnameinfo bodies and required helpers. Existing IPv6-disabled policy retained. No socket transport, reachability, interface enumeration, DNS success, TLS or actual game claim; strict integration and reference tests required.')
    target.write_text(json.dumps(result,indent=2)+'\n'); (out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],report=str(target),bindings=7)))

if __name__=='__main__': main()
