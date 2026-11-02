#ifndef PS4JAVA_C1_ORBIS_BYTES_COMPAT_HPP
#define PS4JAVA_C1_ORBIS_BYTES_COMPAT_HPP
// Public OpenJDK's BSD x86 byte-order header expects FreeBSD libc names.
// OpenOrbis supplies a different libc. Clang's typed builtins preserve all
// input bits and emit x86 byte-swap instructions; no OS/ABI change is needed.
#define __bswap16(value) __builtin_bswap16(value)
#define __bswap32(value) __builtin_bswap32(value)
#define __bswap64(value) __builtin_bswap64(value)
#endif
