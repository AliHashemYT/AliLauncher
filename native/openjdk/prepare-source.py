"""Produce explicit, hash-recorded Orbis overlays without editing pinned sources."""
import hashlib
import pathlib


def replace_function(text, signature, body):
    if text.count(signature) != 1:
        raise RuntimeError("Pinned function anchor differs: " + signature)
    start = text.index(signature)
    opening = text.index("{", start)
    depth = 1
    position = opening + 1
    while depth:
        if text[position] == "{": depth += 1
        if text[position] == "}": depth -= 1
        position += 1
    return text[:opening + 1] + "\n" + body + "\n" + text[position - 1:]


def extract_function(text, signature):
    if text.count(signature) != 1:
        raise RuntimeError("Pinned thread function anchor differs: " + signature)
    start = text.index(signature)
    opening = text.index("{", start)
    depth = 1
    position = opening + 1
    while depth:
        if text[position] == "{": depth += 1
        if text[position] == "}": depth -= 1
        position += 1
    return text[start:position]


def prepare_threads(source, output):
    text = source.read_text(encoding="utf-8")
    notices = text[:text.index("*/") + 2]
    signatures = ["static void *thread_native_entry(Thread *thread)", "bool os::create_thread(",
                  "bool os::create_main_thread(JavaThread* thread)",
                  "bool os::create_attached_thread(JavaThread* thread)",
                  "void os::pd_start_thread(Thread* thread)", "void os::free_thread(OSThread* osthread)"]
    includes = ['runtime/os.hpp', 'runtime/thread.inline.hpp', 'runtime/osThread.hpp',
                'runtime/mutexLocker.hpp', 'memory/resourceArea.hpp', 'logging/log.hpp', 'logging/logStream.hpp',
                'signals_posix.hpp', 'utilities/debug.hpp', 'utilities/globalDefinitions.hpp']
    generated = notices + "\n// Pinned BSD pthread lifecycle functions; signal ABI remains a blocked gate.\n"
    generated += "\n".join('#include "' + name + '"' for name in includes)
    generated += "\n#include <pthread.h>\n#include <orbis/libkernel.h>\n"
    generated += "\npthread_t os::Bsd::_main_thread;\nint os::Bsd::_page_size = -1;\n"
    generated += "pid_t os::Bsd::gettid() { return static_cast<pid_t>(scePthreadGetthreadid()); }\n"
    for signature in signatures:
        function = extract_function(text, signature)
        function = function.replace("pthread_attr_t attr;", "pthread_attr_t attr = {};")
        generated += "\n" + function + "\n"
    # Keep upstream's priority-policy-zero behavior. Its numeric table is only
    # a logical mapping in that mode, not an Orbis native scheduling scale.
    priority_anchor = 'int os::java_to_os_priority[CriticalPriority + 1] = {'
    start = text.index(priority_anchor)
    end = text.index('};', start) + 2
    generated += '\n// BSD logical priorities, used only with OS priority changes disabled.\n'
    generated += text[start:end] + '\n'
    generated += '\n#include "runtime/globals.hpp"\n'
    generated += '''
OSReturn os::set_native_priority(Thread* thread, int newpri) {
  if (!UseThreadPriorities || ThreadPriorityPolicy == 0) return OS_OK;
  // No unverified BSD scheduling numbers are sent to the Orbis kernel.
  return OS_ERR;
}
OSReturn os::get_native_priority(const Thread* const thread, int *priority_ptr) {
  if (priority_ptr == NULL) return OS_ERR;
  if (!UseThreadPriorities || ThreadPriorityPolicy == 0) {
    *priority_ptr = java_to_os_priority[NormPriority];
    return OS_OK;
  }
  *priority_ptr = -1;
  return OS_ERR;
}
'''
    target = output / "overlays/orbis_threads.cpp"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(generated, encoding="utf-8")
    return target, {"upstreamSource": str(source), "upstreamSourceSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                    "compiledSource": str(target), "compiledSourceSha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                    "extractedFunctionSignatures": signatures,
                    "changes": ["Use scePthreadGetthreadid for real native thread ID", "Zero-initialize oversized SDK thread-attribute backing storage",
                                "Retain upstream BSD logical priority table and disabled OS priority policy; reject active native scheduling changes"],
                    "priorityPolicy": "Only ThreadPriorityPolicy=0 or UseThreadPriorities=false is supported; table values are not Orbis native priorities",
                    "signalAbiVerified": False, "executionAllowed": False}


def prepare_source(source, output):
    if source.as_posix().endswith('src/hotspot/os_cpu/bsd_zero/os_bsd_zero.cpp'):
        text = source.read_text(encoding='utf-8')
        anchor = '#include "jvm.h"'
        if text.count(anchor) != 1:
            raise RuntimeError('Zero signal-context include anchor changed')
        text = text.replace(anchor, anchor + '\n#include "orbis_signal_context.h"')
        text = replace_function(text, 'address os::Posix::ucontext_get_pc(const ucontext_t* uc)', '''
  Ps4jvmSignalContext decoded = {};
  return ps4jvm_read_signal_context(uc, PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES, &decoded) == 0
      ? reinterpret_cast<address>(decoded.pc) : NULL;
''')
        target = output / 'overlays/os_bsd_zero.cpp'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        return target, {'compiledSource': str(target),
            'compiledSourceSha256': hashlib.sha256(target.read_bytes()).hexdigest(),
            'changes': ['Bounded native saved-PC reader using verified console register prefix; saved-PC writes and fault recovery remain unsupported']}
    if source.as_posix().endswith('src/hotspot/share/classfile/classLoader.cpp'):
        text = source.read_text(encoding='utf-8')
        text = replace_function(text, 'void ClassLoader::load_jimage_library()', '''
  assert(JImageOpen == NULL, "should not load jimage library twice");
  // Embed the genuine target reader with the JVM instead of loading a desktop
  // .so. Java/native PRX loading remains a separate platform integration task.
  JImageOpen = &JIMAGE_Open;
  JImageClose = &JIMAGE_Close;
  JImageFindResource = &JIMAGE_FindResource;
  JImageGetResource = &JIMAGE_GetResource;
''')
        target = output / 'overlays/classLoader.cpp'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        return target, {'compiledSource': str(target),
                        'compiledSourceSha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                        'changes': ['Bind genuine statically linked Orbis JIMAGE reader functions; no desktop native library loading']}
    if source.as_posix().endswith("src/hotspot/os/posix/os_posix.cpp"):
        text = source.read_text(encoding="utf-8")
        anchor = '#include "jvm.h"'
        if text.count(anchor) != 1:
            raise RuntimeError("POSIX include anchor differs from pinned source")
        text = text.replace(anchor, anchor + '\n#include "orbis_clock.hpp"\n#include "orbis_module_bridge.h"')
        text = text.replace("clock_gettime(", "ps4jvm_clock_gettime(")
        # The SDK clock constants are not the kernel values. Until the actual
        # condattr ABI is tested, preserve pthread's default realtime clock.
        guard = "#if !defined(__NetBSD__)"
        if text.count(guard) != 1:
            raise RuntimeError("POSIX condattr guard differs from pinned source")
        text = text.replace(guard, "#if !defined(__NetBSD__) && !defined(__ORBIS__)")
        for kind, name in (("cond", "_condAttr"), ("mutex", "_mutexAttr")):
            declaration = f"static pthread_{kind}attr_t {name}[1];"
            if text.count(declaration) != 1:
                raise RuntimeError("Pinned pthread attribute declaration differs: " + declaration)
            wide_storage = (f"alignas(void*) static unsigned char {name}Storage[sizeof(void*)] = {{}};\n"
                            f"static pthread_{kind}attr_t* const {name} = "
                            f"reinterpret_cast<pthread_{kind}attr_t*>({name}Storage);")
            text = text.replace(declaration, wide_storage)
        text = replace_function(text, "void* os::get_default_process_handle()", "  return ps4jvm_bootstrap_module();")
        text = replace_function(text, "void* os::dll_lookup(void* handle, const char* name)",
                                "  void* address = NULL;\n  const int code = ps4jvm_module_lookup(handle, name, &address);\n  if (code) { errno = code > 0 ? code : EIO; return NULL; }\n  return address;")
        text = replace_function(text, "void os::dll_unload(void *lib)",
                                '  const int code = ps4jvm_module_close(lib);\n  if (code) warning("Orbis module unload failed: %d", code);')
        target = output / "overlays/os_posix.cpp"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target, {
            "compiledSource": str(target),
            "compiledSourceSha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "changes": ["Use verified Orbis wall and monotonic clock adapters",
                        "Retain default realtime pthread condition clock until native condattr ABI is tested",
                        "Allocate aligned pointer-width native mutexattr and condattr storage instead of undersized SDK declarations",
                        "Use project module tokens for native symbol lookup and unloading; default token must be supplied by the launcher"],
        }
    return source, {}
