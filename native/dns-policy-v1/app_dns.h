#ifndef PS4JAVA_APPLICATION_DNS_H
#define PS4JAVA_APPLICATION_DNS_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Ps4ApplicationDnsReport {
    int code,configured,override_active;
    int wrapper_calls,override_calls,real_calls;
    int gai_calls,gai_returned,gai_successes,last_gai_code,last_gai_errno;
    char primary[16],secondary[16];
} Ps4ApplicationDnsReport;
/* Once per process, before lookups. Two null addresses select system DNS.
   No firmware setter, resolver reimplementation or machine setting is used. */
int ps4java_dns_configure(const char*,const char*,void(*)(const char*));
void ps4java_dns_report(Ps4ApplicationDnsReport*);
#ifdef __cplusplus
}
#endif
#endif
