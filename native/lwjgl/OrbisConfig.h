/* Native Orbis compile configuration. This does not identify Orbis as Linux. */
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <inttypes.h>
#define LWJGL_ORBIS 1
#define DISABLE_WARNINGS() \
    _Pragma("GCC diagnostic push") \
    _Pragma("GCC diagnostic ignored \"-Wunused-parameter\"") \
    _Pragma("GCC diagnostic ignored \"-Wunused-but-set-variable\"") \
    _Pragma("GCC diagnostic ignored \"-Wsign-compare\"")
#define ENABLE_WARNINGS() _Pragma("GCC diagnostic pop")
#define JNIEXPORT_CRITICAL static
#define CRITICAL(function) _JavaCritical_##function
