#ifndef PS4J_FFI_PROBE_H
#define PS4J_FFI_PROBE_H
#ifdef __cplusplus
extern "C" {
#endif
#define PS4J_FFI_PROBE_CASES 9
typedef struct Ps4jFfiProbeReport {
    unsigned int schema;
    unsigned int case_count;
    unsigned int passed;
    unsigned int failed;
    int case_codes[PS4J_FFI_PROBE_CASES];
    /* ENOSYS: closure allocation/execution has not been validated. */
    int closure_code;
} Ps4jFfiProbeReport;
/* Runs real ffi_prep_cif/ffi_call invocations. Zero means all call cases pass;
 * closure_code is independent and never contributes a fabricated pass.
 */
int ps4j_ffi_probe(Ps4jFfiProbeReport *report);
const char *ps4j_ffi_probe_case_name(unsigned int index);
const char *ps4j_ffi_version(void);
#ifdef __cplusplus
}
#endif
#endif
