#ifndef PS4JAVA_C1_NATIVE_FPE_CODES_HPP
#define PS4JAVA_C1_NATIVE_FPE_CODES_HPP

#include <signal.h>

#if defined(__ORBIS__)
// OpenOrbis 0.5.4's musl signal.h uses Linux's ordering for these two
// si_code values. The native BSD ABI uses INTOVF=1 and INTDIV=2. Actual
// FW11.00 C1 compiledDiv(19,0) delivered SIGFPE/si_code=2 at its IDIV.
// Public reference: FreeBSD releng/9.0 sys/sys/signal.h, FPE_* definitions.
// Override only these C1 translation units; do not change SDK headers,
// signal structures, signal numbers, FP code values, or other runtimes.
#undef FPE_INTOVF
#undef FPE_INTDIV
#define FPE_INTOVF 1
#define FPE_INTDIV 2
#endif

#endif
