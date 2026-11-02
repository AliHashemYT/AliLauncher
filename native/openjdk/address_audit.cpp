#include "address_audit.h"
#include <stddef.h>
#include <string.h>
#include <errno.h>
namespace {
constexpr uint64_t guard=UINT64_C(0x197ca52486b30def);
struct Segment { uint64_t start; uint32_t size; int32_t protection; };
struct Module { uint64_t size; char name[256]; Segment segments[4]; uint32_t count; uint8_t fingerprint[20]; };
static_assert(sizeof(Module)==352 && offsetof(Module, segments)==264, "native module view");
extern "C" int query_protection(void*, void**, void**, int32_t*) __asm__("sceKernelQueryMemoryProtection");
extern "C" int module_list(uint32_t*, size_t, size_t*) __asm__("sceKernelGetModuleList");
extern "C" int module_info(uint32_t, Module*) __asm__("sceKernelGetModuleInfo");
Ps4jvmAddressRange query(uint64_t address) {
    struct { uint64_t before; void* start; void* end; int32_t protection; uint32_t padding; uint64_t after; }
        output={guard, nullptr, nullptr, 0, 0x915eca72U, guard};
    Ps4jvmAddressRange result={};
    result.code=address >= 16384 ? query_protection(reinterpret_cast<void*>(address), &output.start,
        &output.end, &output.protection) : EINVAL;
    result.canaries_intact=output.before==guard && output.after==guard && output.padding==0x915eca72U;
    result.start=reinterpret_cast<uint64_t>(output.start); result.end=reinterpret_cast<uint64_t>(output.end);
    result.protection=output.protection;
    result.contains_address=!result.code && result.canaries_intact && result.start <= address && address < result.end;
    return result;
}
}
extern "C" void ps4jvm_address_audit(uint64_t pc, Ps4jvmAddressAudit* report) {
    if (!report) return;
    *report={}; report->canaries_intact=1;
    report->pc=query(pc);
    report->control=query(reinterpret_cast<uint64_t>(&ps4jvm_address_audit));
    struct { uint64_t before; uint32_t value[256]; uint64_t after; } list={guard, {}, guard};
    struct { uint64_t before; size_t value; uint64_t after; } count={guard, SIZE_MAX, guard};
    report->list_code=module_list(list.value, 256, &count.value);
    report->canaries_intact=list.before==guard && list.after==guard && count.before==guard && count.after==guard;
    if (report->list_code || !report->canaries_intact || !count.value || count.value>256) return;
    report->count=static_cast<unsigned>(count.value);
    for (unsigned i=0; i<report->count; ++i) {
        struct { uint64_t before; Module value; uint64_t after; } info={guard, {}, guard};
        info.value.size=sizeof(info.value);
        auto& output=report->modules[i]; output.handle=list.value[i];
        output.code=module_info(list.value[i], &info.value);
        output.canaries_intact=info.before==guard && info.after==guard;
        if (!output.canaries_intact) { report->canaries_intact=0; return; }
        output.segment_count=info.value.count;
        // Record bounded raw fields even when the undocumented count is invalid.
        const unsigned char* bytes=reinterpret_cast<const unsigned char*>(&info.value);
        for (unsigned n=8; n<sizeof(Module); ++n) output.output_changed |= bytes[n] != 0;
        for (unsigned n=0; n<4; ++n) {
            output.starts[n]=info.value.segments[n].start;
            output.sizes[n]=info.value.segments[n].size;
            output.protections[n]=info.value.segments[n].protection;
        }
        ++report->completed;
    }
}
