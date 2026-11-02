"""Compile the real pinned BSD selector/pipe closure without mutating the VM.

Native FileDispatcher/NativeThread and IOUtil descriptor cache are reused.
No TCP, TLS, asynchronous channel, or target execution is claimed here.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, importlib.util, json, os, re, subprocess
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd'; SDK=ROOT/'.deps/openorbis-0.5.4'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
METHODS={
    'KQueue':{'keventSize':'()I','identOffset':'()I','filterOffset':'()I','flagsOffset':'()I',
              'create':'()I','register':'(IIII)I','poll':'(IJIJ)I'},
    'IOUtil':{'makePipe':'(Z)J','configureBlocking':'(Ljava/io/FileDescriptor;Z)V',
              'write1':'(IB)I','drain':'(I)Z'},
    'Net':{'initIDs':'()V','isExclusiveBindAvailable':'()I','shouldShutdownWriteBeforeClose0':'()Z',
           'pollinValue':'()S','polloutValue':'()S','pollerrValue':'()S','pollhupValue':'()S',
           'pollnvalValue':'()S','pollconnValue':'()S'}}

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/nio-selector-build-v1.json'; assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-selector-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];functions=[];patches=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);image=read('java-xml-image-v1.json');init=read('nio-initializers-build-v1.json');stream=read('nio-stream-build-v1.json')
    assert stream['bindingCount']==14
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
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
    spec=importlib.util.spec_from_file_location('selector_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    staged=out/'staged';headers=out/'headers';java=[]
    for name in (*METHODS,'IOStatus'):
        branch='bsd' if name=='KQueue' else 'share'
        src=SOURCE/('src/java.base/'+branch+'/classes/sun/nio/ch')/(name+'.java');pinned(src)
        dst=staged/'sun/nio/ch'/src.name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(src.read_bytes());bind(dst);java.append(dst)
    jmods=Path(image['javaBaseJmod']['path']).parent
    for name in ('java.base','java.xml','java.desktop','java.logging','java.management','jdk.unsupported'):bind(jmods/(name+'.jmod'))
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base',
         '--patch-module','java.base='+str(staged),'-implicit:none','-source','17','-target','17','-h',headers,'-d',out/'header-classes',*java],'generate-pinned-headers')
    inventory=[]
    for name,methods in METHODS.items():
        h=headers/('sun_nio_ch_'+name+'.h');bind(h)
        entries=re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',h.read_text())
        chosen=[dict(clazz=name,method=n,descriptor=d,returnType=t,symbol=s,arguments=a.strip()) for n,d,t,s,a in entries if n in methods]
        assert {x['method']:x['descriptor'] for x in chosen}==methods;inventory+=chosen
    def notice(p):return p.read_text().split('*/',1)[0]+'*/\n'
    def pick(p,s):
        pinned(p);text=extract.extract_function(p.read_text(),s)
        functions.append(dict(source=binding(p),signature=s,bodySha256=hashlib.sha256(text.encode()).hexdigest()));return text
    units=[];queue=SOURCE/'src/java.base/bsd/native/libnio/ch/KQueue.c';pinned(queue)
    text=queue.read_text();assert text.count('#include <sys/event.h>')==1
    text=text.replace('#include <sys/event.h>','#include "orbis_event.h"')
    dst=out/'kqueue.c';dst.write_text(text);bind(dst);units.append(dst);bind(HERE/'orbis_event.h')
    patches.append('KQueue uses the installed SDK event structure, asserted layout, independent field helper and real raw imports; every JNI function body unchanged')
    io=SOURCE/'src/java.base/unix/native/libnio/ch/IOUtil.c'
    text=notice(io)+'''\n#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_IOUtil.h"
'''
    body=pick(io,'static int\nconfigureBlocking(')
    anchor='    int flags = fcntl(fd, F_GETFL);';assert body.count(anchor)==1
    body=body.replace(anchor,anchor+'\n    if (flags < 0) return -1;')
    text+=body+'\n'
    patches.append('configureBlocking propagates F_GETFL failure instead of computing flags from -1')
    for row in inventory:
        if row['clazz']!='IOUtil':continue
        body=pick(io,row['symbol']+'(')
        if row['method']=='write1':
            a='    return convertReturnVal(env, write(fd, &c, 1), JNI_FALSE);';assert body.count(a)==1
            body=body.replace(a,'    int n;\n    RESTARTABLE(write(fd, &c, 1), n);\n    return convertReturnVal(env, n, JNI_FALSE);')
            patches.append('write1 retries EINTR so Java wakeup cannot mark an unwritten byte as delivered')
        if row['method']=='drain':
            a='        int n = read(fd, buf, sizeof(buf));';assert body.count(a)==1
            body=body.replace(a,'        int n;\n        RESTARTABLE(read(fd, buf, sizeof(buf)), n);')
            patches.append('drain retries EINTR before changing Java wakeup state')
        text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n'
    dst=out/'selector_pipe.c';dst.write_text(text);bind(dst);units.append(dst)
    net=io.parent/'Net.c';text=notice(net)+'''\n#include <poll.h>
#include "jni.h"
#include "jni_util.h"
#include "net_util.h"
#include "sun_nio_ch_Net.h"
static jclass isa_class;
static jmethodID isa_ctorID;
'''
    for row in inventory:
        if row['clazz']=='Net':text+='JNIEXPORT '+row['returnType']+' JNICALL\n'+pick(net,row['symbol']+'(')+'\n'
    dst=out/'selector_net_init.c';dst.write_text(text);bind(dst);units.append(dst)
    constants=Path(init['outputDirectory'])/'headers';bind(constants/'classfile_constants.h')
    includes=[headers,HERE,constants,ROOT/'native/ps4',*[SOURCE/p for p in (
        'src/java.base/share/native/include','src/java.base/unix/native/include',
        'src/java.base/share/native/libjava','src/java.base/unix/native/libjava',
        'src/hotspot/share/include','src/hotspot/os/posix/include',
        'src/java.base/share/native/libnet','src/java.base/unix/native/libnet',
        'src/java.base/share/native/libnio/ch','src/java.base/unix/native/libnio/ch')]]
    flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections',
           '-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-isysroot',SDK,'-isystem',SDK/'include']
    for p in includes:flags+=['-I',p]
    compiled=[]
    for src in units:
        obj=out/(src.stem+'.o');run([LLVM/'clang.exe',*flags,'-H','-c',src,'-o',obj],'compile-'+src.stem)
        for l in Path(commands[-1]['log']['path']).read_text().splitlines():
            m=re.fullmatch(r'\.+ (.+)',l)
            if m and Path(m[1]).is_file():
                p=Path(m[1]);pinned(p) if p.is_relative_to(SOURCE) else bind(p)
        compiled.append(dict(source=bind(src),object=bind(obj)))
    archive=out/'libnio-selector-orbis-v1.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in compiled]],'archive');bind(archive)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'defined-symbols')
    names=sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M)));assert names==sorted(x['symbol'] for x in inventory) and len(names)==20
    imports=run([LLVM/'llvm-readelf.exe','--dyn-syms',SDK/'lib/libkernel.so'],'sdk-raw-imports')
    for name in ('kqueue','kevent','pipe','fcntl','read','write','close'):assert re.search(r'\b'+name+r'\s*$',imports,re.M),name
    for p in (SOURCE/'LICENSE',SOURCE/'ASSEMBLY_EXCEPTION',SOURCE/'ADDITIONAL_LICENSE_INFO'):pinned(p)
    bind(SDK/'lib/libkernel.so')
    for row in list(inputs.values()):assert binding(row['path'])==row
    result=dict(schema=1,status='compiled_pinned_bsd_selector_and_pipe_closure',sourceCommit=PIN,outputDirectory=str(out),
        archive=bind(archive),units=compiled,generatedHeaders=[bind(p) for p in headers.glob('*.h')],jniMethods=inventory,nativeBindings=names,bindingCount=20,
        upstreamFunctions=functions,patches=patches,eventBytes=32,eventOffsets=dict(ident=0,filter=8,flags=10,fflags=12,data=16,udata=24),
        reusedDescriptorCache=True,reusedFileDispatcherAndNativeThread=True,rawQueueImports=['kqueue','kevent'],
        inputs=list(inputs.values()),commands=commands,vmRebuilt=False,javaImageChanged=False,consoleTested=False,nativePlay=False,
        scope='Real pinned BSD KQueue plus pipe/Net initializer dependencies. Compile only; actual-body JNI reference, strict current link and native/Java hardware probes required. TCP, TLS, asynchronous channels and complete selector error recovery are outside this milestone.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],bindings=20,report=str(target))))
if __name__=='__main__':main()
