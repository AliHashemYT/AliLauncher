#include "embedded_preflight_probe.h"
#include "orbis_builtin_java.h"
#include <errno.h>
extern "C" int ps4jvm_register_compiled_java();

int ps4jvm_embedded_preflight(Ps4jvmEmbeddedPreflight* report, void (*stage)(const char*)) {
    if (!report || !stage) return EINVAL;
    *report = {};
    report->numeric_code=report->mapping_code=report->signal_code=report->jump_code=report->builtin_code=ENOSYS;
    stage("embedded numeric memory queries");
    report->numeric_code=ps4jvm_audit_numeric_memory(&report->numeric);
    stage("embedded 32MiB mapping contract");
    report->mapping_code=ps4jvm_audit_bounded_mapping(32U*1024U*1024U,&report->mapping);
    stage("embedded Zero signal preflight");
    report->signal_code=ps4jvm_zero_signal_preflight(&report->signals);
    stage("embedded Zero jump pair preflight");
    report->jump_code=ps4jvm_zero_jump_probe(&report->jump);
    stage("embedded static libjava symbols");
    report->builtin_code=ps4jvm_register_compiled_java();
    if (!report->builtin_code) {
        const char* names[]={"JNI_OnLoad_java","Java_java_lang_System_registerNatives",
                            "Java_jdk_internal_util_SystemProps_00024Raw_platformProperties",
                            "Java_java_io_FileInputStream_readBytes"};
        for (const char* name : names) {
            void* address=nullptr;
            report->builtin_code=ps4jvm_builtin_java_lookup(ps4jvm_builtin_java_handle(),name,&address);
            if (report->builtin_code || !address) { if(!report->builtin_code)report->builtin_code=EPROTO; break; }
            ++report->symbols_checked;
        }
    }
    // Native primitives are observed; neither JVM creation nor bytecode is run.
    return report->mapping_code ? report->mapping_code : report->signal_code ? report->signal_code : report->jump_code ? report->jump_code : report->builtin_code;
}

void ps4jvm_embedded_preflight_json(FILE* file,const Ps4jvmEmbeddedPreflight* r) {
    fprintf(file,",\"jvmEmbeddedPreflight\":{\"javaExecuted\":false,\"jniVmCreated\":false,\"numericCode\":%d,\"mappingCode\":%d,\"signalCode\":%d,\"jumpCode\":%d,\"builtinCode\":%d,\"symbolsChecked\":%u,\"jump\":{\"saveCode\":%d,\"changeCode\":%d,\"restoredQueryCode\":%d,\"cleanupCode\":%d,\"casesCompleted\":%u,\"resumedValue\":%u,\"maskRestored\":%u,\"canariesIntact\":%u,\"pairMaskError\":%llu},\"numeric\":[",
        r->numeric_code,r->mapping_code,r->signal_code,r->jump_code,r->builtin_code,r->symbols_checked,
        r->jump.save_code,r->jump.change_code,r->jump.restored_query_code,r->jump.cleanup_code,r->jump.cases_completed,r->jump.resumed_value,r->jump.mask_restored,r->jump.canaries_intact,(unsigned long long)r->jump.pair_mask_error);
    const Ps4jvmMemoryQueryCase* numbers[]={&r->numeric.page,&r->numeric.physical,&r->numeric.real};
    for(unsigned i=0;i<3;++i) { const auto& n=*numbers[i];
        fprintf(file,"%s{\"mib\":[%d,%d],\"nativeReturn\":%d,\"callCode\":%d,\"validationCode\":%d,\"width\":%u,\"value\":%llu,\"canariesIntact\":%u}",
            i?",":"",n.mib[0],n.mib[1],n.native_return,n.call_code,n.validation_code,n.width,(unsigned long long)n.value,n.canaries_intact);
    }
    fprintf(file,"],\"mapping\":[");
    const Ps4jvmMappingAuditCase* mappings[]={&r->mapping.sdk_flags,&r->mapping.bsd_flags};
    for(unsigned i=0;i<2;++i) { const auto& m=*mappings[i];
        fprintf(file,"%s{\"anonymousFlag\":%u,\"finalCode\":%d,\"reserveCode\":%d,\"commitCode\":%d,\"protectNoneCode\":%d,\"resetCode\":%d,\"recommitCode\":%d,\"releaseCode\":%d,\"readbackPassed\":%u,\"resetZeroPassed\":%u,\"released\":%u,\"reservedBytes\":%llu,\"writtenBytes\":%llu,\"verifiedBytes\":%llu,\"resetVerifiedBytes\":%llu}",
            i?",":"",m.anonymous_flag,m.final_code,m.reserve_code,m.commit_code,m.protect_none_code,m.reset_code,m.recommit_code,m.release_code,m.readback_passed,m.reset_zero_passed,m.released,
            (unsigned long long)m.reserved_bytes,(unsigned long long)m.written_bytes,(unsigned long long)m.verified_bytes,(unsigned long long)m.reset_verified_bytes);
    }
    const auto& s=r->signals;
    fprintf(file,"],\"signals\":{\"queryCodes\":[");
    for(unsigned i=0;i<PS4JVM_ZERO_SIGNAL_COUNT;++i)fprintf(file,"%s%d",i?",":"",s.query_codes[i]);
    fprintf(file,"],\"queriedSignals\":%u,\"canariesIntact\":%u,\"installed\":%u,\"delivered\":%u,\"maskCode\":%d,\"installCode\":%d,\"readbackCode\":%d,\"sendCode\":%d,\"contextCode\":%d,\"restoreActionCode\":%d,\"restoreMaskCode\":%d,\"restoredCode\":%d,\"handlerRetained\":%u,\"actionReadbackMatches\":%u,\"maskReadbackMatches\":%u,\"deliveredSignal\":%d,\"infoSignal\":%d,\"savedPc\":%llu,\"savedSp\":%llu,\"savedFp\":%llu}}",
        s.queried_signals,s.canaries_intact,s.installed,s.delivered,s.mask_code,s.install_code,s.readback_code,s.send_code,s.context_code,s.restore_action_code,s.restore_mask_code,s.restored_code,s.handler_retained,s.action_readback_matches,s.mask_readback_matches,s.delivered_signal,s.info_signal,(unsigned long long)s.saved_pc,(unsigned long long)s.saved_sp,(unsigned long long)s.saved_fp);
}
