#ifndef PS4JVM_BUILTIN_JAVA_H
#define PS4JVM_BUILTIN_JAVA_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef void (*Ps4jvmBuiltinFunction)(void);
typedef struct Ps4jvmBuiltinSymbol {
    const char* name;
    Ps4jvmBuiltinFunction function;
} Ps4jvmBuiltinSymbol;
/* Called before starting the VM. The sorted table and its strings must remain
 * immutable for the application's lifetime. No JNI implementation is replaced. */
int ps4jvm_register_builtin_java(const Ps4jvmBuiltinSymbol* symbols, size_t count);
void* ps4jvm_builtin_java_handle(void);
int ps4jvm_builtin_java_lookup(void* handle, const char* name, void** address);
#ifdef __cplusplus
}
#endif
#endif
