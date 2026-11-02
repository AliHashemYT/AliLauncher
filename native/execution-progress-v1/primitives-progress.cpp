#include "progress.h"
#include "orbis_heap.h"
extern "C" __attribute__((weak,noinline)) void ps4java_game_heap_stage(const char*) {}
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
#include "orbis_io.h"
#include "runtime_host.h"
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


#include "zero_runtime_config.h"
#include "signals_posix.hpp"
#include "runtime/globals_extension.hpp"
#include "runtime/flags/jvmFlag.hpp"
#include "runtime/flags/jvmFlagAccess.hpp"
// OpenOrbis's musl header uses a Linux anonymous bit. Native Orbis mmap
// forwards the flags without translation. Override only this generated unit.
#undef MAP_ANON
#define MAP_ANON 0x1000
extern "C" void ps4jvm_zero_runtime_trace(unsigned) __attribute__((weak));
extern "C" void ps4jvm_zero_vm_trace(unsigned) __attribute__((weak));
namespace {
Ps4jvmZeroRuntimeReport zero_state = {3};
const uint64_t pinned_image_bytes = 35736145ULL;
const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;
const uint64_t probe_audit_bytes = 128ULL * 1024ULL * 1024ULL;
const uint64_t max_ram_policy_bytes = 2048ULL * 1024ULL * 1024ULL;
const uint64_t class_space_policy_bytes = 16ULL * 1024ULL * 1024ULL;
const uint64_t max_metaspace_policy_bytes = 128ULL * 1024ULL * 1024ULL;
int native_error(int result) { return result == 0 ? 0 : (errno > 0 ? errno : EIO); }
void enter_zero_stage(unsigned stage) {
  zero_state.stage = startup_state.phase = stage;
  if (ps4jvm_zero_runtime_trace) ps4jvm_zero_runtime_trace(stage);
}
int regular_file(const char* path, uint64_t* bytes) {
  Ps4jvmIoStat metadata = {};
  errno = 0;
  const int result = ps4jvm_io_stat(path, &metadata);
  if (result) return native_error(result);
  if ((metadata.st_mode & 0170000) != 0100000 || metadata.st_size < 0) return EINVAL;
  *bytes = static_cast<uint64_t>(metadata.st_size);
  return 0;
}
int validate_image(const char* home, uint64_t expected, uint64_t* observed) {
  zero_state.image_map_code = zero_state.image_unmap_code = 0;
  zero_state.image_mapped_bytes = 0;
  char path[4096];
  const int count = ::snprintf(path, sizeof(path), "%s/lib/modules", home);
  if (count <= 0 || static_cast<size_t>(count) >= sizeof(path)) return ENAMETOOLONG;
  int code = regular_file(path, observed);
  if (code) return code;
  if (expected != pinned_image_bytes || *observed != expected) return EPROTO;
  errno = 0;
  const int fd = ::open(path, O_RDONLY);
  if (fd < 0) return errno > 0 ? errno : EIO;
  // Validate through the production fd metadata adapter too. No SDK struct
  // stat ever crosses the native import from this bootstrap check.
  Ps4jvmIoStat opened = {};
  errno = 0;
  const int metadata_code = ps4jvm_io_fstat(fd, &opened);
  if (metadata_code) code = native_error(metadata_code);
  else if ((opened.st_mode & 0170000) != 0100000 || opened.st_size != static_cast<int64_t>(expected)) code = EPROTO;
  unsigned char header[8] = {};
  if (!code) {
    size_t read_bytes = 0;
    while (read_bytes != sizeof(header)) {
      errno = 0;
      const ssize_t count = ::read(fd, header + read_bytes, sizeof(header) - read_bytes);
      if (count < 0 && errno == EINTR) continue;
      if (count <= 0) { code = count < 0 && errno > 0 ? errno : EIO; break; }
      read_bytes += static_cast<size_t>(count);
    }
    const unsigned char expected_header[8] = {0xda, 0xda, 0xfe, 0xca, 0, 0, 1, 0};
    if (!code && ::memcmp(header, expected_header, sizeof(header))) code = EPROTO;
    if (!code) {
      if (expected > SIZE_MAX) code = EOVERFLOW;
      else {
        // Match the production jimage reader's complete read-only file map.
        // MAP_SHARED=1 is the native BSD flag, with no anonymous-map bits.
        errno = 0;
        void* mapped = ::mmap(NULL, static_cast<size_t>(expected), PROT_READ, 0x01, fd, 0);
        if (mapped == MAP_FAILED) {
          zero_state.image_map_code = errno > 0 ? errno : EIO;
          code = zero_state.image_map_code;
        } else {
          zero_state.image_mapped_bytes = expected;
          if (!mapped || ::memcmp(mapped, expected_header, sizeof(expected_header))) code = EPROTO;
          errno = 0;
          zero_state.image_unmap_code = native_error(::munmap(mapped, static_cast<size_t>(expected)));
          if (!code) code = zero_state.image_unmap_code;
        }
      }
    }
  }
  errno = 0;
  const int closed = ::close(fd);
  return code ? code : native_error(closed);
}
bool bounded_mapping_passed(const Ps4jvmBoundedMappingAudit& report) {
  const Ps4jvmMappingAuditCase& bsd = report.bsd_flags;
  return report.schema == 1 && report.requested_bytes == probe_audit_bytes &&
      bsd.anonymous_flag == 0x1000 && bsd.final_code == 0 &&
      bsd.reserve_code == 0 && bsd.commit_code == 0 && bsd.protect_none_code == 0 &&
      bsd.reset_code == 0 && bsd.recommit_code == 0 && bsd.release_code == 0 &&
      bsd.readback_passed && bsd.reset_zero_passed && bsd.released &&
      bsd.reserved_bytes == probe_audit_bytes && bsd.written_bytes == probe_audit_bytes &&
      bsd.verified_bytes == probe_audit_bytes && bsd.reset_verified_bytes == probe_audit_bytes;
}
}
extern "C" void ps4jvm_zero_record_vm_phase(unsigned phase) {
  zero_state.vm_phase = phase;
  if (ps4jvm_zero_vm_trace) ps4jvm_zero_vm_trace(phase);
}
extern "C" void ps4jvm_zero_record_polling_pages(uint64_t page, uint64_t allocation,
                                                 uint64_t reserved, int bad, int good) {
  zero_state.vm_page_bytes = page;
  zero_state.polling_allocation_bytes = allocation;
  zero_state.polling_reserved_address = reserved;
  zero_state.polling_bad_protect_code = bad;
  zero_state.polling_good_protect_code = good;
}
extern "C" void ps4jvm_zero_record_canonicalizer(int resolve_code, int module_id, uint64_t address,
                                                unsigned stage, int native_errno, int adapter_code) {
  zero_state.canonicalizer_resolve_code = resolve_code;
  zero_state.canonicalizer_module_id = module_id;
  zero_state.canonicalizer_backend_address = address;
  zero_state.canonicalizer_native_errno = native_errno;
  zero_state.canonicalizer_adapter_code = adapter_code;
  zero_state.canonicalizer_native_returned = stage >= 2;
  zero_state.canonicalizer_native_succeeded = stage == 3;
  if (stage == 1) ++zero_state.canonicalizer_native_calls;
}
extern "C" void ps4jvm_get_zero_runtime_report(Ps4jvmZeroRuntimeReport* report) {
  if (report) *report = zero_state;
}
extern "C" int ps4jvm_configure_zero_runtime(const Ps4jvmPropertiesConfig* properties,
                                             const char* module, uint64_t image_bytes) {
  if (initialization_started) return EBUSY;
  zero_state = {}; zero_state.schema = 4;
  zero_state.polling_bad_protect_code = zero_state.polling_good_protect_code = ENOSYS;
  zero_state.canonicalizer_resolve_code = zero_state.canonicalizer_native_errno = ENOSYS;
  zero_state.canonicalizer_adapter_code = ENOSYS;
  zero_state.canonicalizer_module_id = -1;
  zero_state.configured_image_bytes = image_bytes;
  int code = !properties || !absolute_path_fits(properties->home_directory) ||
      !absolute_path_fits(properties->temporary_directory) || !absolute_path_fits(module) ? EINVAL : 0;
  if (!code) {
    zero_state.image_code = validate_image(properties->home_directory, image_bytes, &zero_state.observed_image_bytes);
    code = zero_state.image_code;
  }
  if (!code) {
    uint64_t module_bytes = 0;
    zero_state.module_code = regular_file(module, &module_bytes);
    if (!zero_state.module_code && module_bytes == 0) zero_state.module_code = EPROTO;
    code = zero_state.module_code;
  }
  if (!code) {
    zero_state.properties_code = ps4jvm_configure_properties(properties);
    code = zero_state.properties_code;
  }
  if (!code) code = ps4jvm_set_runtime_paths(properties->home_directory, module, properties->temporary_directory);
  zero_state.configuration_code = code;
  zero_state.configured = code == 0;
  return code;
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
    return static_cast<char*>(ps4java_game_reserve(bytes));
}

bool os::pd_commit_memory(char* addr, size_t bytes, bool executable) {
    const int code = ps4java_game_protect(addr, bytes, 1, 1, executable ? 1 : 0);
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

bool os::pd_release_memory(char* addr, size_t bytes) { return ps4java_game_release(addr, bytes) == 0; }

char* os::pd_attempt_reserve_memory_at(char* addr, size_t bytes, bool executable) {
    return static_cast<char*>(ps4java_game_attempt_reserve_at(addr, bytes));
}

bool os::pd_uncommit_memory(char* addr, size_t bytes, bool executable) {
    const int code = ps4java_game_uncommit(addr, bytes);
    if (code) errno = code;
    return code == 0;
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
    const int code = ps4java_game_protect(addr, bytes, flags & PROT_READ, flags & PROT_WRITE, flags & PROT_EXEC);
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
  ps4java_exec_progress_register((uintptr_t)Thread::current_or_null(), (uint32_t)scePthreadGetthreadid(), name);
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

  enter_zero_stage(1);
  if (!zero_state.configured || zero_state.configuration_code) {
    warning("Orbis Zero runtime must be configured before JNI_CreateJavaVM");
    return JNI_ERR;
  }
  zero_state.priority_code = ThreadPriorityPolicy == 0 ? 0 : EINVAL;
  if (zero_state.priority_code) {
    warning("Orbis Zero probe requires ThreadPriorityPolicy=0");
    return JNI_ERR;
  }
  enter_zero_stage(2);
  zero_state.max_ram_policy_bytes = static_cast<uint64_t>(MaxRAM);
  zero_state.max_heap_policy_bytes = static_cast<uint64_t>(MaxHeapSize);
  zero_state.max_ram_explicit = JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxRAM));
  zero_state.max_heap_explicit = JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxHeapSize));
  // These are explicit bounded probe policies, never reported physical RAM.
  zero_state.limits_code = zero_state.max_ram_explicit && zero_state.max_heap_explicit &&
      JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(CompressedClassSpaceSize)) &&
      JVMFlag::is_cmdline(FLAG_MEMBER_ENUM(MaxMetaspaceSize)) &&
      MaxRAM == max_ram_policy_bytes && MaxHeapSize == probe_heap_bytes &&
      CompressedClassSpaceSize == class_space_policy_bytes && MaxMetaspaceSize == max_metaspace_policy_bytes &&
      InitialHeapSize <= probe_heap_bytes && UseSerialGC && ReduceSignalUsage &&
      !UseNUMA && !UseNUMAInterleaving && !UseLargePages && !MaxFDLimit &&
      !PerfAllowAtExitRegistration && AllocateHeapAt == NULL ? 0 : EINVAL;
  if (zero_state.limits_code) {
    warning("Orbis Zero requires explicit MaxRAM=2048m/Xmx1024m/CompressedClassSpaceSize=16m/MaxMetaspaceSize=128m and the documented SerialGC probe options");
    return JNI_ERR;
  }
  Ps4jvmPropertiesReport properties = {};
  zero_state.properties_code = ps4jvm_get_properties_report(&properties);
  if (!zero_state.properties_code && (!properties.configured || properties.configuration_code || !properties.canaries_intact))
    zero_state.properties_code = properties.configuration_code ? properties.configuration_code : EPROTO;
  if (zero_state.properties_code) return JNI_ERR;
  enter_zero_stage(3);
  zero_state.mapping_code = ps4jvm_audit_bounded_mapping(probe_audit_bytes, &zero_state.mapping);
  if (!zero_state.mapping_code && !bounded_mapping_passed(zero_state.mapping)) zero_state.mapping_code = EPROTO;
  // memory_code now names the actual bounded contract in this generated build;
  // physical/available counters still return their native unsupported status.
  startup_state.memory_code = zero_state.mapping_code;
  if (zero_state.mapping_code) return JNI_ERR;
  ps4java_game_heap_stage("Game direct-memory audit begin");
  const int direct_heap_code = ps4java_game_heap_audit(probe_heap_bytes);
  ps4java_game_heap_stage("Game direct-memory audit returned");
  if (direct_heap_code) { startup_state.memory_code = direct_heap_code; return JNI_ERR; }
  enter_zero_stage(4);
  zero_state.image_code = validate_image(runtime_home, zero_state.configured_image_bytes, &zero_state.observed_image_bytes);
  startup_state.runtime_image_code = zero_state.image_code;
  if (zero_state.image_code) return JNI_ERR;
  uint64_t module_bytes = 0;
  zero_state.module_code = regular_file(runtime_module_path, &module_bytes);
  if (!zero_state.module_code && !module_bytes) zero_state.module_code = EPROTO;
  if (zero_state.module_code) return JNI_ERR;
  enter_zero_stage(5);
  zero_state.signal_code = ps4jvm_zero_signal_preflight(&zero_state.signals);
  if (!zero_state.signal_code && (zero_state.signals.queried_signals != PS4JVM_ZERO_SIGNAL_COUNT ||
      !zero_state.signals.canaries_intact || zero_state.signals.delivered != 1 ||
      zero_state.signals.handler_retained || !zero_state.signals.action_readback_matches ||
      !zero_state.signals.mask_readback_matches || zero_state.signals.restored_code ||
      zero_state.signals.restore_action_code || zero_state.signals.restore_mask_code)) zero_state.signal_code = EPROTO;
  if (zero_state.signal_code) return JNI_ERR;
  enter_zero_stage(6);
  zero_state.jump_code = ps4jvm_zero_jump_probe(&zero_state.jump);
  if (!zero_state.jump_code && (zero_state.jump.cases_completed != 2 || !zero_state.jump.canaries_intact ||
      !zero_state.jump.mask_restored || zero_state.jump.pair_mask_error || zero_state.jump.cleanup_code)) zero_state.jump_code = EPROTO;
  if (zero_state.jump_code) return JNI_ERR;
  // Actual pinned BSD startup ordering. No synthetic JNI_OK shortcut.
  DEBUG_ONLY(os::set_mutex_init_done();)
  enter_zero_stage(7);
  os::Posix::init_2();
  enter_zero_stage(8);
  zero_state.posix_signals_code = PosixSignals::init();
  if (zero_state.posix_signals_code != JNI_OK) return JNI_ERR;
  enter_zero_stage(9);
  zero_state.minimum_stack_code = Posix::set_minimum_stack_sizes();
  if (zero_state.minimum_stack_code != JNI_OK) return JNI_ERR;
  enter_zero_stage(10);
  return JNI_OK;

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
