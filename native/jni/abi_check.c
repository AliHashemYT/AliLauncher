#include <jni.h>
#include <stdint.h>

/* Compile against the target's Unix JNI definitions, never Windows JNI types. */
_Static_assert(sizeof(void*) == 8, "Orbis pointers must be 64-bit");
_Static_assert(sizeof(long) == 8, "Orbis uses LP64");
_Static_assert(sizeof(jlong) == 8, "JNI long must be 64-bit");
_Static_assert(sizeof(jint) == 4, "JNI int must be 32-bit");
_Static_assert(sizeof(jbyte) == 1 && (jbyte)-1 < 0, "JNI byte must be signed");
_Static_assert(sizeof(jboolean) == 1, "JNI boolean must be 8-bit");

int ps4j_jni_abi_compiled(void) { return 0; }
