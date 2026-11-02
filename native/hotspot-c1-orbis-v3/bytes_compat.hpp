#ifndef PS4JAVA_C1_ORBIS_BYTES_COMPAT_HPP
#define PS4JAVA_C1_ORBIS_BYTES_COMPAT_HPP
// Include the existing OpenOrbis libc declarations before HotSpot's BSD
// inline byte-order functions. Do not redefine libc or compiler builtins.
#include <endian.h>
#endif
