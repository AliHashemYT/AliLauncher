"""Adapt the pinned C2 library to the embedded game's JNI registry."""
from pathlib import Path
import shutil


def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError('Pinned source changed at ' + anchor[:70])
    return text.replace(anchor, replacement)


def prepare(core, archive, old_archive, libdir, out, llvm, bind, run):
    shutil.copyfile(core['archive']['path'], archive)
    objects = []
    for member in ('os-posix-os_posix.o', 'share-runtime-os.o'):
        unit = next(u for u in core['units'] if u['member'] == member)
        source = Path(unit['source']['path'])
        assert bind(source) == unit['source']
        text = '#include "orbis_builtin_java.h"\n' + source.read_text(encoding='utf8')
        checks = [('void* os::native_java_library() {', 'if (void* builtin = ps4jvm_builtin_java_handle()) return builtin;')]
        if member.startswith('os-posix'):
            checks = [('void* os::get_default_process_handle() {', 'if (void* builtin = ps4jvm_builtin_java_handle()) return builtin;'),
                      ('void* os::dll_lookup(void* handle, const char* name) {',
                       'if (handle && handle == ps4jvm_builtin_java_handle()) {\n'
                       '    void* address = NULL;\n    if (!ps4jvm_builtin_java_lookup(handle, name, &address)) return address;\n'
                       '    return NULL;\n  }')]
        for signature, body in checks:
            text = once(text, signature, signature+'\n  '+body)
        generated = out/source.name
        generated.write_text(text, encoding='utf8')
        obj = out/member
        command = list(unit['command'])
        command[1:1] = ['-I',str(Path(__file__).resolve().parents[1]/'openjdk')]
        command[command.index('-c')+1] = str(generated)
        command[command.index('-o')+1] = str(obj)
        run(command,out,'compile-embedded-'+member)
        objects.append(obj)
    run([llvm/'llvm-ar.exe','r',archive,*objects],out,'update-C2-registry')
    names = ['zero-builtin-registry.o','zero-orbis-semaphore.o','orbis_zero_signals.o',
             'orbis_zero_sigjmp-asm.o','orbis_zero_sigjmp.o','zero-native-realpath.o']
    run([llvm/'llvm-ar.exe','x',old_archive,*names],out,'extract-platform-helpers')
    return [out/name for name in names] + [libdir/'native_dlfcn.o']


def bootstrap(game, out, run):
    command = next(list(row['command']) for row in game['commands'] if any(s.endswith('zero_bootstrap_gpu.cpp') for s in row['command']))
    source = Path(command[command.index('-c')+1])
    text = source.read_text(encoding='utf8')
    text = '#include <stdint.h>\nextern "C" int orbis_configure_runtime_v2(const char*,const char*,const char*);\n' + text
    text = once(text, 'ps4jvm_configure_zero_runtime(&config,"/app0/eboot.bin",PS4JAVA_ZERO_IMAGE_BYTES);',
        'ps4jvm_configure_properties(&config);\n    if (!r->configuration_code) r->configuration_code = '
        'orbis_configure_runtime_v2("/app0/runtime",orbiscraft_java_directory(),"/data/ps4java");')
    text = 'extern "C" int ali_c2_game_profile();\n' + text
    text = once(text, 'if(!r)return EINVAL;', 'if(!r || !ali_c2_game_profile())return EINVAL;')
    text = once(text, '-XX:CICompilerCount=1', '-XX:CICompilerCount=2')
    text = once(text, '-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*', '-XX:-TieredCompilation')
    text = once(text, '{const_cast<char*>("-XX:+UseSerialGC"),nullptr}', '{const_cast<char*>("-XX:+UseParallelGC"),nullptr},{const_cast<char*>("-XX:ParallelGCThreads=2"),nullptr}')
    text = text[:text.index('extern "C" void ps4jvm_zero_bootstrap_json(')] + r"""
// Preserve the native realpath adapter's observations without reading C1 VM internals.
static unsigned canonicalPhase, canonicalCalls;
static int canonicalError;
extern "C" void ps4jvm_zero_record_vm_phase(unsigned phase) {
    __atomic_store_n(&canonicalPhase,phase,__ATOMIC_RELAXED);
}
extern "C" void ps4jvm_zero_record_canonicalizer(int,int error,uint64_t,unsigned calls,int,int) {
    __atomic_store_n(&canonicalCalls,calls,__ATOMIC_RELAXED);
    __atomic_store_n(&canonicalError,error,__ATOMIC_RELAXED);
}
extern "C" void ps4jvm_zero_bootstrap_json(FILE* f,const Ps4jvmZeroBootstrapReport* r) {
    fprintf(f,",\"c2GameBootstrap\":{\"code\":%d,\"created\":%s,\"destroyReturned\":%s,\"canonicalizerPhase\":%u,\"canonicalizerCalls\":%u,\"canonicalizerError\":%d}",
            r->code,r->create_returned && r->create_code==JNI_OK?"true":"false",r->destroy_returned?"true":"false",
            __atomic_load_n(&canonicalPhase,__ATOMIC_RELAXED),__atomic_load_n(&canonicalCalls,__ATOMIC_RELAXED),
            __atomic_load_n(&canonicalError,__ATOMIC_RELAXED));
}
"""
    (out/source.name).write_text(text, encoding='utf8')
    command[1:1] = ['-I',str(source.parent)]
    command[command.index('-c')+1] = str(out/source.name)
    obj = out/'zero_bootstrap_gpu.o'
    command[command.index('-o')+1] = str(obj)
    run(command,out,'compile-C2-game-bootstrap')
    return obj
