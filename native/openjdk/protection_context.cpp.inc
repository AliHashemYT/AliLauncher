// Independent read-only anchors using the API observed on hardware in 1.14.
namespace {
extern "C" int query_protection(void*, void**, void**, int32_t*) __asm__("sceKernelQueryMemoryProtection");
struct ModuleSegment { uint64_t start; uint32_t size; int32_t protection; };
struct ModuleInfo { uint64_t size; char name[256]; ModuleSegment segments[4]; uint32_t count; uint8_t fingerprint[20]; };
static_assert(sizeof(ModuleInfo)==352 && offsetof(ModuleInfo,count)==328, "bounded module view");
extern "C" int module_list(uint32_t*, size_t, size_t*) __asm__("sceKernelGetModuleList");
extern "C" int module_info(uint32_t, ModuleInfo*) __asm__("sceKernelGetModuleInfo");
struct Range { int code; unsigned intact, executable; uint64_t start, end; int protection; };
Range address_range(uint64_t address) {
    struct { uint64_t before; void* start; void* end; int32_t protection; uint32_t padding; uint64_t after; }
        output={guard,nullptr,nullptr,0,0x6a139f52U,guard};
    Range result={};
    result.code=address>=16384 ? query_protection(reinterpret_cast<void*>(address),&output.start,&output.end,&output.protection) : EINVAL;
    result.intact=output.before==guard && output.after==guard && output.padding==0x6a139f52U;
    result.start=reinterpret_cast<uint64_t>(output.start); result.end=reinterpret_cast<uint64_t>(output.end);
    result.protection=output.protection;
    result.executable=!result.code && result.intact && result.start>=16384 && result.start<=address &&
        address<result.end && (result.protection & 5)==5;
    if (!result.intact) result.code=EFAULT;
    else if (!result.code && !result.executable) result.code=EPROTO;
    return result;
}
int module_addresses(Ps4jvmContextReport* report, uint64_t pc, uint64_t control) {
    struct { uint64_t before; uint32_t value[256]; uint64_t after; } list={guard,{},guard};
    struct { uint64_t before; size_t value; uint64_t after; } count={guard,SIZE_MAX,guard};
    report->module_failure_reason="none";
    report->module_list_code=module_list(list.value,256,&count.value);
    report->module_canaries_intact=list.before==guard && list.after==guard && count.before==guard && count.after==guard;
    if (!report->module_canaries_intact) { report->module_failure_reason="list_canary"; return EFAULT; }
    if (report->module_list_code) { report->module_failure_reason="list_api"; return ENOSYS; }
    if (!count.value || count.value>256) { report->module_failure_reason="list_count"; return EPROTO; }
    report->module_count=static_cast<unsigned>(count.value);
    for(size_t i=0;i<count.value;++i) {
        struct { uint64_t before; ModuleInfo value; uint64_t after; } info={guard,{},guard};
        info.value.size=sizeof(ModuleInfo);
        report->module_failure_handle=list.value[i];
        report->module_info_code=module_info(list.value[i],&info.value);
        report->module_returned_size=info.value.size;
        if(info.before!=guard || info.after!=guard) {
            report->module_canaries_intact=0; report->module_failure_reason="info_canary"; return EFAULT;
        }
        if(report->module_info_code) { report->module_failure_reason="info_api"; return EPROTO; }
        if(info.value.size!=sizeof(ModuleInfo)) { report->module_failure_reason="info_size"; return EPROTO; }
        if(!info.value.count || info.value.count>4) { report->module_failure_reason="segment_count"; return EPROTO; }
        for(unsigned n=0;n<info.value.count;++n) {
            const auto& segment=info.value.segments[n];
            if(!segment.size || segment.start<16384 || segment.start>UINT64_MAX-segment.size) {
                report->module_failure_reason="segment_range"; return EPROTO;
            }
            if((segment.protection & 5)!=5) continue;
            if(segment.start<=control && control<segment.start+segment.size) report->control_executable_module=1;
            if(segment.start<=pc && pc<segment.start+segment.size) {
                report->pc_executable_module=1; report->pc_segment_start=segment.start;
                report->pc_segment_end=segment.start+segment.size; report->pc_segment_protection=segment.protection;
            }
        }
    }
    report->module_failure_handle=0;
    if(!report->control_executable_module || !report->pc_executable_module) {
        report->module_failure_reason="address_membership"; return EPROTO;
    }
    return 0;
}
}
extern "C" int ps4jvm_context_probe(Ps4jvmContextReport* report) {
    if(!report) return EINVAL;
    *report={}; report->context_base_bytes=64;
    report->signal_code=ps4jvm_candidate_signal_probe(&report->signal);
    // Delivery is independent of whether the saved register prefix validates.
    if(report->signal.delivered==1 && report->signal.info_signal==30 && report->signal.canaries_intact &&
       !report->signal.query_code && !report->signal.mask_code && !report->signal.install_code && !report->signal.send_code)
        report->signal_code=0;
    report->selectors_match=report->signal.context_present && saved_cs==0x43 && saved_ss==0x3b;
    report->context_code=report->signal.delivered!=1 ? ENOSYS : report->signal.context_layout_matches && report->selectors_match ? 0 : EPROTO;
    report->restoration_code=report->signal.restore_code ? report->signal.restore_code : report->signal.handler_retained ? EBUSY : report->signal.delivered!=1 ? ENOSYS : 0;
    const uint64_t pc=report->signal.delivered==1 ? report->signal.saved_pc : 0;
    const uint64_t control=reinterpret_cast<uint64_t>(&ps4jvm_context_probe);
    Range saved=address_range(pc), own=address_range(control);
    report->mapping_code=saved.code; report->mapping_canaries_intact=saved.intact;
    report->pc_executable_mapping=saved.executable; report->mapping_start=saved.start;
    report->mapping_end=saved.end; report->mapping_protection=saved.protection;
    report->control_mapping_code=own.code; report->control_canaries_intact=own.intact;
    report->control_executable_mapping=own.executable; report->control_start=own.start;
    report->control_end=own.end; report->control_protection=own.protection;
    report->address_code=saved.code ? saved.code : own.code;
    report->module_validation_code=module_addresses(report,pc,control);
    // A separate module ABI diagnostic never rewrites the signal or range result.
    if(report->signal_code) return report->signal_code;
    if(report->context_code) return report->context_code;
    if(report->restoration_code) return report->restoration_code;
    return report->address_code;
}
