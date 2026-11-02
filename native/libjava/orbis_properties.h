#ifndef PS4JVM_LIBJAVA_ORBIS_PROPERTIES_H
#define PS4JVM_LIBJAVA_ORBIS_PROPERTIES_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4jvmPropertiesConfig {
    const char* home_directory;
    const char* temporary_directory;
    /* Explicit launcher policy, not a claim that native chdir succeeded. */
    const char* working_directory;
    const char* user_name;
    /* UTF-8 is the port's encoding policy; locale defaults to English without
     * inventing a region or reading ABI-sensitive locale structures. */
    const char* language;
    const char* country;
} Ps4jvmPropertiesConfig;
typedef struct Ps4jvmPropertiesReport {
    unsigned schema, configured, frozen, canaries_intact;
    int configuration_code, cwd_code, release_code;
    unsigned user_dir_configured, user_name_configured, locale_configured;
    unsigned kernel_release_available;
    char observed_working_directory[1024];
    char observed_kernel_release[128];
} Ps4jvmPropertiesReport;
/* Configure before JNI_CreateJavaVM. Paths are copied and checked with the
 * production Orbis metadata adapter; no environment-derived home or passwd ABI.
 * Once GetJavaProperties returns the cached table, reconfiguration is rejected.
 * The launcher must use absolute profile paths or separately establish chdir. */
int ps4jvm_configure_properties(const Ps4jvmPropertiesConfig* config);
int ps4jvm_get_properties_report(Ps4jvmPropertiesReport* report);
#ifdef __cplusplus
}
#endif
#endif
