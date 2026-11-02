/* Orbis implementations of actual HotSpot os methods. VM initialization remains
 * explicitly blocked until signal ABI and full runtime-image integration pass. */
#include "runtime/os.hpp"
#include "logging/log.hpp"
#include "gc/shared/gc_globals.hpp"
#include "runtime/arguments.hpp"
#include "runtime/globals.hpp"
#include "runtime/java.hpp"
#include "runtime/thread.inline.hpp"
#include "utilities/ostream.hpp"
#include "utilities/debug.hpp"
#include "orbis_module_bridge.h"
#include "orbis_vm_config.h"
#include "orbis_memory.h"
#include "../libjava/orbis_io.h"
#include "../ps4/runtime_host.h"
#include <orbis/libkernel.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

namespace {
jlong initial_time_count = 0;
bool initialization_started = false;
Ps4jvmStartupState startup_state = {};
char runtime_home[4096] = {};
char runtime_module_path[4096] = {};
char runtime_temporary_path[4096] = {};
bool absolute_path_fits(const char* path) {
  return path && path[0] == '/' && strnlen(path, 4096) < 4096;
}
}

extern "C" void ps4jvm_get_startup_state(Ps4jvmStartupState* result) {
  if (result) *result = startup_state;
}

extern "C" int ps4jvm_set_runtime_paths(const char* home, const char* module, const char* temporary) {
  if (initialization_started) return EBUSY;
  if (!absolute_path_fits(home) || !absolute_path_fits(module) || !absolute_path_fits(temporary)) return EINVAL;
  strcpy(runtime_home, home);
  strcpy(runtime_module_path, module);
  strcpy(runtime_temporary_path, temporary);
  return 0;
}

int os::vm_page_size() {
    const size_t page = ps4j_page_size();
    guarantee(page && page <= INT_MAX, "Orbis page size is unavailable");
    return static_cast<int>(page);
}

jlong os::elapsed_counter() { return javaTimeNanos() - initial_time_count; }
julong os::physical_memory() {
  uint64_t bytes = 0;
  return ps4jvm_physical_memory(&bytes) == 0 ? bytes : 0;
}
julong os::available_memory() {
  Ps4jvmMemoryReport report = {};
  return ps4jvm_query_memory(&report) == 0 ? report.available_bytes : 0;
}
jlong os::elapsed_frequency() { return 1000000000LL; }
double os::elapsedTime() { return static_cast<double>(elapsed_counter()) / elapsed_frequency(); }
int os::vm_allocation_granularity() { return vm_page_size(); }

char* os::pd_reserve_memory(size_t bytes, bool executable) {
    // Reservation is PROT_NONE; requested access is applied during commit.
    return static_cast<char*>(ps4j_reserve(bytes));
}

bool os::pd_commit_memory(char* addr, size_t bytes, bool executable) {
    const int code = ps4j_protect(addr, bytes, 1, 1, executable ? 1 : 0);
    if (code) errno = code;
    return code == 0;
}

bool os::pd_commit_memory(char* addr, size_t bytes, size_t alignment_hint, bool executable) {
    // BSD also treats realignment as a hint. Base page alignment is enforced
    // by runtime_host; this port does not request or claim large pages.
    return pd_commit_memory(addr, bytes, executable);
}

void os::pd_commit_memory_or_exit(char* addr, size_t bytes, bool executable, const char* message) {
    if (!pd_commit_memory(addr, bytes, executable)) {
        vm_exit_out_of_memory(bytes, OOM_MMAP_ERROR, "%s", message);
    }
}

void os::pd_commit_memory_or_exit(char* addr, size_t bytes, size_t alignment_hint,
                                 bool executable, const char* message) {
    pd_commit_memory_or_exit(addr, bytes, executable, message);
}

bool os::pd_release_memory(char* addr, size_t bytes) { return ps4j_release(addr, bytes) == 0; }

char* os::pd_attempt_reserve_memory_at(char* addr, size_t bytes, bool executable) {
    if (!addr || !bytes || bytes % vm_page_size() || reinterpret_cast<uintptr_t>(addr) % vm_page_size()) {
        errno = EINVAL;
        return NULL;
    }
    // Use a hint, not MAP_FIXED: probing an exact reservation must never
    // replace another region. Release any reservation made at another address.
    void* result = ::mmap(addr, bytes, PROT_NONE, MAP_ANON | MAP_PRIVATE, -1, 0);
    if (result == MAP_FAILED) return NULL;
    if (result != addr) { ::munmap(result, bytes); errno = EADDRNOTAVAIL; return NULL; }
    return static_cast<char*>(result);
}

bool os::pd_uncommit_memory(char* addr, size_t bytes, bool executable) {
    if (!addr || !bytes || bytes % vm_page_size() || reinterpret_cast<uintptr_t>(addr) % vm_page_size()) {
        errno = EINVAL;
        return false;
    }
    // Replace only the VM-owned reservation passed by HotSpot. This restores
    // a PROT_NONE anonymous mapping and discards the old committed contents.
    return ::mmap(addr, bytes, PROT_NONE, MAP_ANON | MAP_PRIVATE | MAP_FIXED, -1, 0) == addr;
}

char* os::pd_map_memory(int descriptor, const char* file_name, size_t offset,
                        char* addr, size_t bytes, bool read_only, bool executable) {
    if (!bytes || offset % vm_page_size()) { errno = EINVAL; return NULL; }
    int protection = PROT_READ | (read_only ? 0 : PROT_WRITE) | (executable ? PROT_EXEC : 0);
    int flags = read_only ? MAP_SHARED : MAP_PRIVATE;
    if (addr) flags |= MAP_FIXED; // HotSpot has reserved the destination region.
    void* result = ::mmap(addr, bytes, protection, flags, descriptor, static_cast<off_t>(offset));
    return result == MAP_FAILED ? NULL : static_cast<char*>(result);
}

char* os::pd_remap_memory(int descriptor, const char* file_name, size_t offset,
                          char* addr, size_t bytes, bool read_only, bool executable) {
    return pd_map_memory(descriptor, file_name, offset, addr, bytes, read_only, executable);
}

bool os::pd_unmap_memory(char* addr, size_t bytes) { return ::munmap(addr, bytes) == 0; }

bool os::protect_memory(char* addr, size_t bytes, ProtType protection, bool is_committed) {
    int flags = PROT_NONE;
    switch (protection) {
        case MEM_PROT_NONE: flags = PROT_NONE; break;
        case MEM_PROT_READ: flags = PROT_READ; break;
        case MEM_PROT_RW: flags = PROT_READ | PROT_WRITE; break;
        case MEM_PROT_RWX: flags = PROT_READ | PROT_WRITE | PROT_EXEC; break;
        default: errno = EINVAL; return false;
    }
    const int code = ps4j_protect(addr, bytes, flags & PROT_READ, flags & PROT_WRITE, flags & PROT_EXEC);
    if (code) errno = code;
    return code == 0;
}

bool os::guard_memory(char* addr, size_t bytes) { return protect_memory(addr, bytes, MEM_PROT_NONE); }
bool os::unguard_memory(char* addr, size_t bytes) { return protect_memory(addr, bytes, MEM_PROT_RW); }

bool os::pd_create_stack_guard_pages(char* addr, size_t bytes) {
  // Commit precedes the separate guard_memory call in HotSpot's guard setup.
  return pd_commit_memory(addr, bytes, false);
}

void os::pd_realign_memory(char*, size_t, size_t) {
  // Alignment hints do not change base-page mappings on this Zero port.
}
void os::pd_free_memory(char*, size_t, size_t) {
  // This is an advisory physical-page discard, not release_memory. Until Orbis
  // madvise flags are verified, preserve contents and the reservation.
}

char* os::pd_attempt_map_memory_to_file_at(char* requested, size_t bytes, int descriptor) {
  char* reserved = pd_attempt_reserve_memory_at(requested, bytes, false);
  if (!reserved) return NULL;
  char* mapped = pd_map_memory(descriptor, NULL, 0, reserved, bytes, false, false);
  if (!mapped) pd_release_memory(reserved, bytes);
  return mapped;
}

int os::current_process_id() { return getpid(); }
intx os::current_thread_id() { return static_cast<intx>(scePthreadGetthreadid()); }

void os::naked_yield() { scePthreadYield(); }
bool os::dont_yield() { return DontYieldALot; }
void os::set_native_thread_name(const char* name) {
  if (!name) return;
  char native_name[32];
  ::snprintf(native_name, sizeof(native_name), "Java: %.25s", name);
  const int code = scePthreadRename(scePthreadSelf(), native_name);
  if (code) log_debug(os, thread)("Orbis thread rename failed: %d", code);
}

int os::open(const char* path, int flags, int mode) { return ::open(path, flags, mode); }

int os::create_binary_file(const char* path, bool rewrite_existing) {
    const int flags = O_WRONLY | O_CREAT | (rewrite_existing ? O_TRUNC : O_EXCL);
    return ::open(path, flags, 0600);
}

jlong os::seek_to_file_offset(int descriptor, jlong offset) {
    return static_cast<jlong>(::lseek(descriptor, static_cast<off_t>(offset), SEEK_SET));
}

const char* os::dll_file_extension() { return ".sprx"; }

void* os::dll_load(const char* path, char* error, int capacity) {
  void* token = ps4jvm_module_open(path);
  if (!token && error && capacity > 0)
    ::snprintf(error, static_cast<size_t>(capacity), "Orbis PRX load failed for %s: errno=%d", path ? path : "<null>", errno);
  return token;
}

bool os::dll_address_to_library_name(address value, char* name, int capacity, int* offset) {
  if (!name || capacity <= 0) return false;
  int32_t module = -1;
  uintptr_t base = 0;
  const int code = ps4jvm_address_module(value, name, static_cast<size_t>(capacity), &module, &base);
  if (code) return false;
  if (offset) {
    const uintptr_t distance = reinterpret_cast<uintptr_t>(value) - base;
    *offset = distance <= INT_MAX ? static_cast<int>(distance) : -1;
  }
  return true;
}

bool os::dll_address_to_function_name(address, char* name, int capacity, int* offset, bool) {
  // sceKernelDlsym resolves name -> address. There is no verified reverse-symbol
  // interface here, and the SDK's dladdr is a weak stub.
  if (name && capacity > 0) name[0] = '\0';
  if (offset) *offset = -1;
  return false;
}

bool os::address_is_in_vm(address value) { return ps4jvm_address_is_bootstrap(value) != 0; }

bool os::find(address value, outputStream* stream) {
  char name[256];
  int offset = -1;
  if (!dll_address_to_library_name(value, name, sizeof(name), &offset)) return false;
  stream->print_cr("%s + %d", name, offset);
  return true;
}

void os::jvm_path(char* destination, int capacity) {
  guarantee(destination && capacity > 0, "JVM path output is invalid");
  guarantee(runtime_module_path[0] && strlen(runtime_module_path) < static_cast<size_t>(capacity),
            "Embedding launcher must configure an absolute Orbis JVM module path");
  strcpy(destination, runtime_module_path);
}

void os::init_system_properties_values() {
  guarantee(runtime_home[0], "Embedding launcher has not configured the Java runtime home");
  Arguments::set_java_home(runtime_home);
  char libraries[4096];
  const int count = ::snprintf(libraries, sizeof(libraries), "%s/lib", runtime_home);
  guarantee(count > 0 && static_cast<size_t>(count) < sizeof(libraries), "Orbis Java library directory is too long");
  Arguments::set_dll_dir(libraries);
  Arguments::set_library_path(libraries);
  char no_extensions[] = "";
  Arguments::set_ext_dirs(no_extensions);
  if (!set_boot_path('/', ':')) {
    // The embedding app must receive JNI_ERR instead of process termination.
    // Record the desired path without claiming an image exists. init_2 below
    // rejects the unavailable image before creating Java threads/class loaders.
    startup_state.runtime_image_code = ENOENT;
    char modules[4096];
    const int size = ::snprintf(modules, sizeof(modules), "%s/lib/modules", runtime_home);
    guarantee(size > 0 && static_cast<size_t>(size) < sizeof(modules), "Orbis module image path is too long");
    Arguments::set_sysclasspath(modules, true);
  }
}

const char* os::get_temp_directory() {
  guarantee(runtime_temporary_path[0], "Embedding launcher has not configured temporary storage");
  return runtime_temporary_path;
}

int os::compare_file_modified_times(const char* first, const char* second) {
  return ps4jvm_io_compare_modified(first, second);
}

struct tm* os::localtime_pd(const time_t* value, struct tm* result) { return ::localtime_r(value, result); }
char* os::local_time_string(char* text, size_t capacity) {
  time_t seconds = ::time(NULL);
  struct tm broken = {};
  if (!::localtime_r(&seconds, &broken) || !::strftime(text, capacity, "%Y-%m-%d %H:%M:%S", &broken)) {
    if (text && capacity) text[0] = '\0';
  }
  return text;
}

void os::get_summary_os_info(char* text, size_t capacity) {
  ::snprintf(text, capacity, "Orbis / OpenOrbis 0.5.4 / Zero research port");
}
void os::get_summary_cpu_info(char* text, size_t capacity) {
  ::snprintf(text, capacity, "x86-64; one active processor by initial research policy");
}
void os::print_os_info(outputStream* stream) {
  stream->print_cr("Orbis Zero research port; OS signals and JVM image are not yet verified");
}
void os::pd_print_cpu_info(outputStream* stream, char* text, size_t capacity) {
  get_summary_cpu_info(text, capacity);
  stream->print_cr("%s", text);
}
void os::print_memory_info(outputStream* stream) {
  stream->print_cr("Orbis base page: %d bytes; physical and available process memory queries unavailable", vm_page_size());
}
void os::print_memory_mappings(char*, size_t, outputStream* stream) {
  stream->print_cr("Orbis VM mapping inventory unavailable");
}
void os::print_dll_info(outputStream* stream) {
  stream->print_cr("Orbis modules use sceKernelLoadStartModule/Dlsym/StopUnloadModule; reverse symbols unavailable");
}

int os::active_processor_count() {
  // This is a scheduling policy for the initial SerialGC/Zero probe, not a
  // claim about physical or firmware-exposed processor counts.
  return ActiveProcessorCount > 0 ? ActiveProcessorCount : 1;
}
size_t os::numa_get_groups_num() { return 1; }
int os::loadavg(double*, int) { errno = ENOTSUP; return -1; }
bool os::is_thread_cpu_time_supported() { return false; }
jlong os::thread_cpu_time(Thread*, bool) { return -1; }
bool os::getTimesSecs(double*, double*, double*) { return false; }
bool os::have_special_privileges() {
  // Always apply the conservative privileged-process policy. Jailbreak and
  // AUTHINFO permissions are not Unix UID/GID privilege evidence.
  return true;
}

void os::print_jni_name_prefix_on(outputStream*, int) { /* System V JNI has no decoration. */ }
void os::print_jni_name_suffix_on(outputStream*, int) { /* System V JNI has no decoration. */ }
void os::os_exception_wrapper(java_call_t function, JavaValue* value, const methodHandle& method,
                              JavaCallArguments* args, JavaThread* thread) { function(value, method, args, thread); }

bool os::start_debugging(char* message, int capacity) {
  if (message && capacity > 0) ::snprintf(message, capacity, "Automatic Orbis debugger attachment unavailable");
  return false;
}
int os::get_core_path(char* message, size_t capacity) {
  if (message && capacity) message[0] = '\0';
  return 0;
}
void os::pause() { for (;;) ::sleep(1); }
extern "C" void breakpoint() { /* Hook for an attached native debugger, as in upstream BSD. */ }
void os::breakpoint() { ::breakpoint(); }

void os::init() {
  initialization_started = true;
  Bsd::set_page_size(vm_page_size());
  Bsd::_main_thread = pthread_self();
  _page_sizes.add(vm_page_size());
  set_processor_count(1); // Initial research scheduling policy only.
  initial_time_count = javaTimeNanos();
  os::Posix::init();
}
jint os::init_2() {
  startup_state.phase = 1;
  if (UseThreadPriorities && ThreadPriorityPolicy != 0) {
    warning("Orbis JVM requires ThreadPriorityPolicy=0; native priority mapping is unverified");
    return JNI_ERR;
  }
  Ps4jvmMemoryReport memory = {};
  startup_state.phase = 2;
  const int memory_code = ps4jvm_query_memory(&memory);
  startup_state.memory_code = memory_code;
  if (memory_code) {
    warning("Orbis JVM memory queries failed: %d; no estimated RAM fallback is used", memory_code);
    return JNI_ERR;
  }
  if (startup_state.runtime_image_code) {
    startup_state.phase = 4;
    warning("Orbis JVM runtime image unavailable: %d", startup_state.runtime_image_code);
    return JNI_ERR;
  }
  // Fail before installing handlers or running a Java thread. Compiling the
  // SDK's mixed signal declarations is not evidence of a correct Orbis ABI.
  warning("Orbis JVM initialization blocked: native signal ABI and runtime image are unverified");
  startup_state.phase = 3;
  return JNI_ERR;
}

bool os::can_commit_large_page_memory() { return false; }
bool os::can_execute_large_page_memory() { return false; }
size_t os::large_page_size() { return 0; }
void os::large_page_init() { /* This Zero port requests only base pages. */ }

char* os::pd_reserve_memory_special(size_t size, size_t alignment, size_t page_size, char* addr, bool executable) {
    errno = ENOTSUP;
    return NULL;
}
bool os::pd_release_memory_special(char* addr, size_t bytes) {
    errno = ENOTSUP;
    return false;
}
