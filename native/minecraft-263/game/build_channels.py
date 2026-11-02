"""AliLauncher by AliHashemYT. Real Java25 channel/file JNI and net bootstrap.

Java25 renamed FileDispatcherImpl to UnixFileDispatcherImpl. Do not ship the
Java17 JNI names or let the minimal graphics probe hide this real-client gap.
"""
import importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('java25-game-channels');commands=[];units=[]
    spec=importlib.util.spec_from_file_location('source_helpers',ROOT/'native/openjdk/prepare-source.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    base=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));headers=Path(base['directory'])/'native-headers'
    config=out/'include';config.mkdir();t=(SOURCE/'src/java.base/share/native/include/classfile_constants.h.template').read_text(encoding='utf8').replace('@@VERSION_CLASSFILE_MAJOR@@','69').replace('@@VERSION_CLASSFILE_MINOR@@','0');(config/'classfile_constants.h').write_text(t,encoding='utf8')
    # javac.exe emits Windows C suffixes; keep the exact numeric values while
    # making only the private generated header valid for target ELF clang.
    for name in ['java_lang_Long.h']:
        text=(headers/name).read_text(encoding='utf8');text=re.sub(r'(?<=\d)i64\b','LL',text);(config/name).write_text(text,encoding='utf8')
    flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-DDONT_ENABLE_IPV6=1','-DLIBRARY_NAME=net','-isysroot',SDK,'-isystem',SDK/'include']
    for p in [config,headers,*[SOURCE/p for p in ['src/java.base/share/native/include','src/java.base/unix/native/include','src/hotspot/share/include','src/hotspot/os/posix/include','src/java.base/share/native/libjava','src/java.base/unix/native/libjava','src/java.base/share/native/libnet','src/java.base/unix/native/libnet','src/java.base/share/native/libnio/ch','src/java.base/unix/native/libnio/ch']]]:flags+=['-I',p]
    # Genuine upstream library initializer and capability checks. These branches
    # probe actual IPv4 sockets; unsupported IPv6 remains explicitly disabled.
    shared=SOURCE/'src/java.base/share/native/libnet/net_util.c';unix=SOURCE/'src/java.base/unix/native/libnet/net_util_md.c'
    s=shared.read_text(encoding='utf8');u=unix.read_text(encoding='utf8')
    generated=s.split('*/',1)[0]+'*/\n#include "net_util.h"\n#include <unistd.h>\nstatic int IPv4_available,IPv6_available,REUSEPORT_available;\nint IPv4_supported(void);int IPv6_supported(void);int reuseport_supported(int);\n'
    for sig in ['JNIEXPORT jint JNICALL ipv4_available()','JNIEXPORT jint JNICALL ipv6_available()','JNIEXPORT jint JNICALL reuseport_available()']:generated+=h.extract_function(s,sig)+'\n'
    generated+='JNIEXPORT jint JNICALL\n'+h.extract_function(s,'DEF_JNI_OnLoad(JavaVM *vm, void *reserved)')+'\n'
    for sig in ['int IPv4_supported()','int IPv6_supported()','int reuseport_supported(']:
        if sig=='int IPv6_supported()':scope=u.split('#if defined(DONT_ENABLE_IPV6)',1)[1].split('#else',1)[0]
        else:scope=u
        # Source spacing is verified by extraction, not guessed JNI prototypes.
        match=re.search(r'(?:jint|int)\s+'+re.escape(sig.split(' ',1)[1]),scope);assert match,sig
        generated+=h.extract_function(scope,match.group())+'\n'
    m=re.search(r'int\s+NET_PlatformInit\s*\(',u);assert m;generated+=h.extract_function(u,m.group())+'\n'
    generated=generated.replace('DEF_JNI_OnLoad(JavaVM *vm, void *reserved)','ali263_net_onload(JavaVM *vm, void *reserved)')
    generated+='\nJNIEXPORT jint JNICALL JNI_OnLoad_net(JavaVM* vm,void* reserved){JNIEnv* env=NULL;if(!vm||(*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)!=JNI_OK||!env)return JNI_ERR;jint code=ali263_net_onload(vm,reserved);return code==JNI_VERSION_1_2&&!(*env)->ExceptionCheck(env)?JNI_VERSION_1_8:JNI_ERR;}\n'
    net=out/'net_initializers.c';net.write_text(generated,encoding='utf8')
    sources=[net,SOURCE/'src/java.base/unix/native/libnio/ch/IOUtil.c',SOURCE/'src/java.base/unix/native/libnio/ch/UnixFileDispatcherImpl.c',SOURCE/'src/java.base/unix/native/libnio/ch/NativeThread.c']
    for p in sources:
        extra=[]
        if p.name=='UnixFileDispatcherImpl.c':extra=['-DFIONREAD=0x4004667fUL']
        if p.name=='NativeThread.c':extra=['-include',ROOT/'native/openjdk/include/orbis_hotspot_signal_abi.h']
        obj=out/(p.stem+'.o');r=run([LLVM/'clang.exe',*flags,*extra,'-c',p,'-o',obj],out,p.stem,180);commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        units.append(dict(source=bind(p),object=bind(obj)))
    archive=out/'libjava25-channels.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,*[r['object']['path'] for r in units]],out,'archive-channels');commands.append(r);assert not r['exitCode']
    r=run([LLVM/'llvm-nm.exe','--defined-only','--extern-only','--format=posix',archive],out,'exports');commands.append(r);assert not r['exitCode']
    names=sorted({l.split()[0] for l in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(l.split())>=3 and l.split()[1]=='T' and l.split()[0].startswith(('Java_','JNI_OnLoad_')) and 'dynamic_net' not in l})
    required=set()
    for name in ['sun_nio_ch_IOUtil.h','sun_nio_ch_UnixFileDispatcherImpl.h','sun_nio_ch_NativeThread.h']:
        required.update(re.findall(r'JNICALL\s+(Java_\w+)\s*\(', (headers/name).read_text(encoding='utf8')))
    assert not required-set(names),sorted(required-set(names))
    report('java25-game-channels-v1.json',dict(schema=1,status='actual_Java25_channel_JNI_compiled',outputDirectory=str(out),archive=bind(archive),symbols=names,allGeneratedChannelBindingsPresent=True,units=units,commands=commands,consoleExecuted=False,fullJavaNetworkingVerified=False))
if __name__=='__main__':main()
