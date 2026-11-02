"""Compile genuine3.4.3 JNI core against actual25 JNI, isolated from Java17."""
from common import *
import importlib.util,tarfile
spec=importlib.util.spec_from_file_location('lwjgl343_source_helpers',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));assert bind(pin['archive']['path'])==pin['archive']
source=Path(pin['sourceDirectory']);core=source/'modules/lwjgl/core/src';out=output('lwjgl343-orbis-native');commands=[];units=[]
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));headers=Path(image['directory'])/'native-headers'
ffi_build=json.loads((ROOT/'artifacts/libffi38-orbis-build-v1.json').read_text(encoding='utf8'))
ffi=ffi_build['archive'];assert bind(ffi['path'])==ffi
ffi_include=Path(ffi_build['includeDirectory']);assert (ffi_include/'ffi.h').is_file()
sources=[core/'main/c'/n for n in ['common_tools.c','org_lwjgl_system_MemoryUtil.c','org_lwjgl_system_ThreadLocalUtil.c','org_lwjgl_system_Upcalls.c']]
sources+=sorted((core/'generated/c').glob('*.c'))
with tarfile.open(pin['archive']['path'],'r:gz') as tar:
    entries={m.name.split('/',1)[1]:m for m in tar.getmembers() if m.isfile() and '/' in m.name}
    for p in sources:assert p.read_bytes()==tar.extractfile(entries[p.relative_to(source).as_posix()]).read()
sources.append(HERE/'lwjgl343/builtin_hook.c')
config=out/'Orbis343Config.h';config.write_text('''/* AliLauncher by AliHashemYT. Explicit Orbis C ABI, not Linux. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#define LWJGL_ORBIS 1
#define DISABLE_WARNINGS()
#define ENABLE_WARNINGS()
#define JNIEXPORT_CRITICAL static
#define CRITICAL(function) _JavaCritical_##function
#define HAS_FFI_UNIX64 1
''',encoding='utf8')
flags=['--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fno-omit-frame-pointer','-fPIC','-fno-stack-protector',
    '-D__ORBIS__=1','-D_GNU_SOURCE=1','-fshort-wchar','-include',config,'-isysroot',SDK,'-isystem',SDK/'include',
    '-I',headers,'-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include',
    '-I',ffi_include,'-I',core/'main/c','-I',core/'generated/c']
for p in sources:
    target=p;text=p.read_text(encoding='utf8')
    if p.name=='common_tools.c':
        # Built-in library lifecycle names; no second generic JNI_OnLoad.
        text='#define JNI_OnLoad ali343_core_onload\n#define JNI_OnUnload ali343_core_onunload\n'+text
        anchor='    pthread_key_t envTLS = 0;';assert text.count(anchor)==1
        text=text.replace(anchor,anchor+'\n    static int ali343_tls_status;\n    static jboolean ali343_tls_ready;',1)
        anchor='        if (pthread_key_create(&envTLS, autoDetach) != 0) {';assert text.count(anchor)==1
        text=text.replace(anchor,'        ali343_tls_status = pthread_key_create(&envTLS, autoDetach);\n        ali343_tls_ready = ali343_tls_status == 0;\n        if (!ali343_tls_ready) {',1)
        anchor='        if (envTLS) {';assert text.count(anchor)==1
        text=text.replace(anchor,'        if (ali343_tls_ready) {',1)
        anchor='            envTLS = 0;';assert text.count(anchor)==1
        text=text.replace(anchor,anchor+'\n            ali343_tls_ready = 0;',1)
        anchor='    tlsInit();\n\n    return JNI_VERSION_1_6;';assert text.count(anchor)==1
        text=text.replace(anchor,'    tlsInit();\n    if (!ali343_tls_ready) return JNI_ERR;\n\n    return JNI_VERSION_1_6;',1)
    elif p.name=='org_lwjgl_system_MemoryUtil.c':
        old=h.extract_function(text,'static int64_t queryPageSize(void)')
        text=text.replace(old,'static int64_t queryPageSize(void) { return getpagesize(); }',1)
        old=h.extract_function(text,'static int64_t queryCacheLineSize(void)')
        text=text.replace(old,'''static int64_t queryCacheLineSize(void) {
    unsigned a,b,c,d;
    if (!__get_cpuid(1,&a,&b,&c,&d) || !(d & (1u<<19))) return 0;
    return ((b>>8)&255u)*8u;
}''',1)
        text='#include <unistd.h>\n#include <cpuid.h>\n'+text
    if text!=p.read_text(encoding='utf8'):
        target=out/p.name;target.write_text('/* AliLauncher altered Orbis lifecycle/platform seam; original LWJGL notices retained. */\n'+text,encoding='utf8')
    obj=out/(p.stem+'.o');r=run([LLVM/'clang.exe',*flags,'-c',target,'-o',obj],out,p.stem,240)
    r.update(upstream=bind(p),compiledSource=bind(target));units.append(r)
    assert not r['exitCode'],r['log']['path'];r['object']=bind(obj)
archive=out/'liblwjgl343-orbis-jni.a';rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+x['object']['path'].replace('\\','/')+'"' for x in units),encoding='utf8')
r=run([LLVM/'llvm-ar.exe','rcs',archive,'@'+str(rsp)],out,'archive');commands.append(r);assert not r['exitCode']
r=run([LLVM/'llvm-nm.exe','--extern-only','--defined-only','--format=posix',archive],out,'actual-exports');commands.append(r);assert not r['exitCode']
symbols=sorted({line.split()[0] for line in Path(r['log']['path']).read_text(encoding='utf8').splitlines() if len(line.split())>=3 and line.split()[1]=='T' and line.split()[0].startswith(('Java_','JNI_On'))})
assert 'JNI_OnLoad_lwjgl' in symbols and 'JNI_OnLoad' not in symbols and len(symbols)>1500
report('lwjgl343-orbis-native-v1.json',dict(schema=1,status='actual_343_JNI_source_archive_built_not_linked_or_executed',
    outputDirectory=str(out),sourcePin=bind(HERE/'lwjgl343-source.lock.json'),units=units,commands=commands,archive=bind(archive),
    jniHeader=bind(SOURCE/'src/java.base/share/native/include/jni.h'),libffi=ffi,configuration=bind(config),symbols=symbols,
    java17JniObjectsReused=False,java25FFMDowncallsPorted=False,consoleExecuted=False,fullLwjglVerified=False))
