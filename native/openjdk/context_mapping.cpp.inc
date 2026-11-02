// Original read-only mapping validation, outside the signal handler.
namespace {
struct NativeMapping {
    uint64_t start, end, offset;
    int32_t protection, type;
    uint32_t flags;
    char name[32];
};
static_assert(sizeof(NativeMapping) == 72 && offsetof(NativeMapping, protection) == 24 &&
    offsetof(NativeMapping, name) == 36, "Native mapping comparison view");
extern "C" int raw_mapping(const void*, int, NativeMapping*, size_t) __asm__("sceKernelVirtualQuery");
}
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport* report) {
    if (!report) return EINVAL;
    *report = {};
    report->context_base_bytes = 64;
    report->mapping_canaries_intact = 1;
    int code = ps4jvm_candidate_signal_probe(&report->signal);
    report->selectors_match = report->signal.context_present && saved_cs == 0x43 && saved_ss == 0x3b;
    if (report->signal.delivered == 1 && report->signal.saved_pc >= 16384) {
        struct { uint64_t before; NativeMapping value; uint64_t after; } query = {guard, {}, guard};
        report->mapping_code = raw_mapping(reinterpret_cast<void*>(report->signal.saved_pc), 0,
                                           &query.value, sizeof(query.value));
        report->mapping_canaries_intact = query.before == guard && query.after == guard;
        report->pc_executable_mapping = !report->mapping_code && report->mapping_canaries_intact &&
            query.value.start <= report->signal.saved_pc && report->signal.saved_pc < query.value.end &&
            (query.value.protection & 5) == 5 && (query.value.flags & 16);
        if (!code && !report->pc_executable_mapping) code = EPROTO;
    } else if (!code) {
        code = EPROTO;
    }
    return code;
}
