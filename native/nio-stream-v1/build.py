"""Build the pinned FileChannel read closure and native-thread interruption code."""
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'.deps/openjdk17-bsd'
SDK=ROOT/'.deps/openorbis-0.5.4';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
METHODS={'FileDispatcherImpl':{'init':'()V','read0':'(Ljava/io/FileDescriptor;JI)I',
    'pread0':'(Ljava/io/FileDescriptor;JIJ)I','write0':'(Ljava/io/FileDescriptor;JI)I',
    'seek0':'(Ljava/io/FileDescriptor;J)J','size0':'(Ljava/io/FileDescriptor;)J',
    'close0':'(Ljava/io/FileDescriptor;)V','preClose0':'(Ljava/io/FileDescriptor;)V',
    'dup0':'(Ljava/io/FileDescriptor;Ljava/io/FileDescriptor;)V','closeIntFD':'(I)V'},
    'NativeThread':{'init':'()V','current':'()J','signal':'(J)V','supportPendingSignals0':'()Z'}}

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/nio-stream-build-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-stream-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];functions=[]
    def bind(p,expected=None):
        value=binding(p)
        if expected:assert value['sha256']==expected['sha256'],str(p)
        inputs[value['path']]=value;return value
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        return p.stdout
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    bind(__file__)
    tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
    blobs={l.split('\t')[1]:l.split('\t')[0].split()[2] for l in tree.splitlines()}
    def pinned(p):
        p=Path(p).resolve();data=p.read_bytes().replace(b'\r\n',b'\n');blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert blobs[p.relative_to(SOURCE).as_posix()]==blob,str(p)
        return bind(p)
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
    spec=importlib.util.spec_from_file_location('nio_stream_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    module_path=ROOT/'artifacts/java-management-image-v2.json';bind(module_path);module=json.loads(module_path.read_text());jmods=Path(module['javaBaseJmod']['path']).parent
    for row in (module['javaBaseJmod'],module['unsupportedJmod'],module['managementJmod']):bind(row['path'],row)
    staged=out/'staged';headers=out/'headers';java=[]
    for name in METHODS:
        src=SOURCE/'src/java.base/unix/classes/sun/nio/ch'/(name+'.java');pinned(src)
        dst=staged/'sun/nio/ch'/src.name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(src.read_bytes());bind(dst);java.append(dst)
    for name in ('IOStatus','IOUtil'):
        src=SOURCE/'src/java.base/share/classes/sun/nio/ch'/(name+'.java');pinned(src)
        dst=staged/'sun/nio/ch'/src.name;dst.write_bytes(src.read_bytes());bind(dst);java.append(dst)
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base',
         '--patch-module','java.base='+str(staged),'-implicit:none','-source','17','-target','17','-h',headers,'-d',out/'header-classes',*java],'generate-pinned-headers')
    inventory=[]
    for name,methods in METHODS.items():
        h=headers/('sun_nio_ch_'+name+'.h');bind(h)
        entries=re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',h.read_text())
        chosen=[dict(clazz=name,method=n,descriptor=d,returnType=t,symbol=s,arguments=a.strip()) for n,d,t,s,a in entries if n in methods]
        assert {x['method']:x['descriptor'] for x in chosen}==methods;inventory+=chosen
    metadata=json.loads((ROOT/'artifacts/libnio-metadata-build.json').read_text());bind(ROOT/'artifacts/libnio-metadata-build.json')
    constants=Path(metadata['generatedHeader']['path']).parent/'classfile_constants.h';bind(constants)
    io=SOURCE/'src/java.base/unix/native/libnio/ch/IOUtil.c'
    dispatcher=io.parent/'FileDispatcherImpl.c';thread=io.parent/'NativeThread.c'
    for p in (io,dispatcher,thread):pinned(p)
    def notice(p):return p.read_text().split('*/',1)[0]+'*/\n'
    def pick(p,signature):
        value=extract.extract_function(p.read_text(),signature)
        functions.append(dict(source=binding(p),signature=signature,bodySha256=hashlib.sha256(value.encode()).hexdigest()))
        return value
    prefix='''
#include <sys/types.h>
#include <sys/socket.h>
#include <unistd.h>
#include <errno.h>
#include "jni.h"
#include "jni_util.h"
#include "jlong.h"
#include "nio.h"
#include "nio_util.h"
#include "sun_nio_ch_FileDispatcherImpl.h"
#include "sun_nio_ch_IOUtil.h"
#include "orbis_io.h"
#define off64_t off_t
#define pread64 pread
#define lseek64 lseek
static int preCloseFD = -1;
// Forward to the already registered initializer's actual cached descriptor ID.
jint fdval(JNIEnv* env,jobject fd) { return Java_sun_nio_ch_IOUtil_fdVal(env,0,fd); }
'''
    code=notice(dispatcher)+prefix
    code+=pick(dispatcher,'static jlong\nhandle(JNIEnv *env, jlong rv, char *msg)')+'\n'
    code+=pick(dispatcher,'static void closeFileDescriptor(JNIEnv *env, int fd)')+'\n'
    patches=[]
    for row in inventory:
        if row['clazz']!='FileDispatcherImpl':continue
        body=pick(dispatcher,'Java_sun_nio_ch_FileDispatcherImpl_'+row['method']+'(')
        if row['method']=='size0':
            assert body.count('struct stat64 fbuf;')==1 and body.count('fstat64(fd, &fbuf)')==1
            body=body.replace('struct stat64 fbuf;','Ps4jvmIoStat fbuf;').replace('fstat64(fd, &fbuf)','ps4jvm_io_fstat(fd, &fbuf)')
            patches.append('size0 uses the already hardware-tested guarded native stat translator; no SDK struct stat passed to kernel')
        code+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n'
    # This helper retains the exact upstream EOF/EAGAIN/EINTR/exception mapping.
    code+='\n'+notice(io)+'\n#include "nio_util.h"\n'+pick(io,'jint\nconvertReturnVal(JNIEnv *env, jint n, jboolean reading)')+'\n'
    channel=out/'file_dispatcher.c';channel.write_text(code,encoding='utf-8');bind(channel)
    code=thread.read_text()
    anchor='    struct sigaction sa, osa;';assert code.count(anchor)==1
    code=code.replace(anchor,'    struct sigaction sa = {0}, osa = {0};')
    anchor='    if (ret != 0)\n#endif\n        JNU_ThrowIOExceptionWithLastError(env, "Thread signal failed");'
    assert code.count(anchor)==1
    code=code.replace(anchor,'    if (ret != 0)\n#endif\n    { errno = ret; JNU_ThrowIOExceptionWithLastError(env, "Thread signal failed"); }')
    code='#include "orbis_declared_compat.h"\n'+code
    thread_target=out/'native_thread.c';thread_target.write_text(code,encoding='utf-8');bind(thread_target)
    patches+=['NativeThread uses the existing console-validated BSD signal layout/constants (SIGIO23), zero-initialized action structs',
              'NativeThread.signal reports pthread_kill returned errno rather than stale ambient errno']
    includes=[headers,constants.parent,ROOT/'native/libjava',ROOT/'native/openjdk/include',
              *[SOURCE/p for p in ('src/java.base/share/native/include','src/java.base/unix/native/include',
              'src/java.base/share/native/libjava','src/java.base/unix/native/libjava',
              'src/hotspot/share/include','src/hotspot/os/posix/include','src/java.base/share/native/libnio/ch',
              'src/java.base/unix/native/libnio/ch')]]
    flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections',
           '-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-isysroot',SDK,'-isystem',SDK/'include']
    for p in includes:flags+=['-I',p]
    units=[]
    for src in (channel,thread_target):
        obj=out/(src.stem+'.o');run([LLVM/'clang.exe',*flags,'-H','-c',src,'-o',obj],'compile-'+src.stem)
        for line in Path(commands[-1]['log']['path']).read_text().splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():
                p=Path(match[1]);pinned(p) if p.is_relative_to(SOURCE) else bind(p)
        units.append(dict(source=binding(src),object=bind(obj)))
    archive=out/'libnio-stream-orbis-v1.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units]],'archive');bind(archive)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'archive-symbols')
    exports=sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M)));assert exports==sorted(x['symbol'] for x in inventory)
    for p in (SOURCE/'LICENSE',SOURCE/'ASSEMBLY_EXCEPTION',SOURCE/'ADDITIONAL_LICENSE_INFO'):pinned(p)
    for v in list(inputs.values()):assert binding(v['path'])==v
    result=dict(schema=1,status='compiled_pinned_file_channel_read_closure',sourceCommit=PIN,outputDirectory=str(out),
                generatedHeaders=[binding(p) for p in headers.glob('*.h')],jniMethods=inventory,nativeBindings=exports,
                bindingCount=len(exports),archive=binding(archive),units=units,upstreamFunctions=functions,patches=patches,
                inputs=list(inputs.values()),commands=commands,consoleTested=False,hostReferencePassed=False,
                vmRebuilt=False,nativePlayEnabled=False,scope='Selected real FileDispatcher and NativeThread operations; compile only. Native init creates a real socketpair and installs SIGIO. Complete VM integration, current-module strict link, fault-reference tests and hardware execution required.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],bindings=len(exports),report=str(target))))
if __name__=='__main__':main()
