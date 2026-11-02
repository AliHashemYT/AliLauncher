#ifndef PS4JAVA_EMBEDDED_PREFLIGHT_H
#define PS4JAVA_EMBEDDED_PREFLIGHT_H
#include "orbis_memory_audit.h"
#include "orbis_zero_signals.h"
#include "orbis_zero_sigjmp.h"
#include <stdio.h>
typedef struct Ps4jvmEmbeddedPreflight {
    int numeric_code, mapping_code, signal_code, jump_code, builtin_code;
    unsigned symbols_checked;
    Ps4jvmNumericMemoryAudit numeric;
    Ps4jvmBoundedMappingAudit mapping;
    Ps4jvmZeroSignalReport signals;
    Ps4jvmZeroJumpReport jump;
} Ps4jvmEmbeddedPreflight;
int ps4jvm_embedded_preflight(Ps4jvmEmbeddedPreflight*, void (*stage)(const char*));
void ps4jvm_embedded_preflight_json(FILE*, const Ps4jvmEmbeddedPreflight*);
#endif
