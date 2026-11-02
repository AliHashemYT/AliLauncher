// Original implementation using SDK module enumeration, outside the callback.
// API comparison: flatz/ps4_remote_pkg_installer/module.c (module list element count).
namespace {
struct NativeMapping {
    uint64_t start, end, offset;
    int32_t protection, type;
    uint32_t flags;
    char name[32];
};
struct ModuleSegment { uint64_t start; uint32_t size; int32_t protection; };
struct ModuleInfo {
    uint64_t size;
    char name[256];
    ModuleSegment segments[4];
    uint32_t count;
    uint8_t fingerprint[20];
};
static_assert(sizeof(ModuleInfo) == 352 && offsetof(ModuleInfo, segments) == 264 &&
    offsetof(ModuleInfo, count) == 328 && sizeof(NativeMapping) == 72, "Pinned native module view");
extern "C" int raw_mapping(const void*, int, NativeMapping*, size_t) __asm__("sceKernelVirtualQuery");
extern "C" int raw_module_list(uint32_t*, size_t, size_t*) __asm__("sceKernelGetModuleList");
extern "C" int raw_module_info(uint32_t, ModuleInfo*) __asm__("sceKernelGetModuleInfo");
bool segment_valid(const ModuleSegment& segment) {
    return segment.size && segment.start >= 16384 && segment.start <= UINT64_MAX - segment.size;
}
bool executable_contains(const ModuleSegment& segment, uint64_t address) {
    return segment_valid(segment) && (segment.protection & 5) == 5 &&
        address >= segment.start && address < segment.start + segment.size;
}
}
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport* report) {
    if (!report) return EINVAL;
    *report = {};
    report->context_base_bytes = 64;
    report->mapping_canaries_intact = report->module_canaries_intact = 1;
    report->mapping_code = report->module_list_code = report->module_info_code = ENOSYS;
    int code = ps4jvm_candidate_signal_probe(&report->signal);
    report->selectors_match = report->signal.context_present && saved_cs == 0x43 && saved_ss == 0x3b;
    // Emulator stubs and undelivered signals never supply a usable context.
    if (report->signal.delivered != 1 || !report->signal.context_layout_matches) return code ? code : EPROTO;
    const uint64_t pc = report->signal.saved_pc;
    struct { uint64_t before; NativeMapping value; uint64_t after; } query = {guard, {}, guard};
    report->mapping_code = raw_mapping(reinterpret_cast<void*>(pc), 0, &query.value, sizeof(query.value));
    report->mapping_canaries_intact = query.before == guard && query.after == guard;
    report->pc_executable_mapping = !report->mapping_code && report->mapping_canaries_intact &&
        query.value.start <= pc && pc < query.value.end &&
        (query.value.protection & 5) == 5 && (query.value.flags & 16);
    struct { uint64_t before; uint32_t value[256]; uint64_t after; } list = {guard, {}, guard};
    struct { uint64_t before; size_t value; uint64_t after; } count = {guard, SIZE_MAX, guard};
    report->module_list_code = raw_module_list(list.value, 256, &count.value);
    report->module_canaries_intact = list.before == guard && list.after == guard &&
        count.before == guard && count.after == guard;
    if (!report->module_canaries_intact) return EFAULT;
    if (report->module_list_code) return code ? code : EPROTO;
    if (!count.value || count.value > 256) return EPROTO;
    report->module_count = static_cast<unsigned>(count.value);
    const uint64_t control = reinterpret_cast<uint64_t>(&ps4jvm_context_probe);
    for (size_t index = 0; index < count.value; ++index) {
        struct { uint64_t before; ModuleInfo value; uint64_t after; } info = {guard, {}, guard};
        info.value.size = sizeof(info.value);
        report->module_info_code = raw_module_info(list.value[index], &info.value);
        if (info.before != guard || info.after != guard) {
            report->module_canaries_intact = 0; return EFAULT;
        }
        if (report->module_info_code) return code ? code : EPROTO;
        if (info.value.size != sizeof(info.value) || !info.value.count || info.value.count > 4) return EPROTO;
        for (unsigned i = 0; i < info.value.count; ++i) {
            const ModuleSegment& segment = info.value.segments[i];
            if (!segment_valid(segment)) return EPROTO;
            if (executable_contains(segment, control)) report->control_executable_module = 1;
            if (executable_contains(segment, pc)) {
                report->pc_executable_module = 1;
                report->pc_segment_start = segment.start;
                report->pc_segment_end = segment.start + segment.size;
                report->pc_segment_protection = segment.protection;
            }
        }
    }
    if (!report->mapping_canaries_intact) return EFAULT;
    if (code) return code;
    return report->control_executable_module && report->pc_executable_module ? 0 : EPROTO;
}
