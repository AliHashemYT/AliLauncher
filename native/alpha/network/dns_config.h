// AliLauncher — created and maintained by AliHashemYT.
#pragma once
#include <stddef.h>
struct AliDnsConfig { bool system; char primary[16], secondary[16]; };
int ali_dns_parse(const char* text, size_t bytes, AliDnsConfig* result);
int ali_dns_read(const char* path, AliDnsConfig* result);
