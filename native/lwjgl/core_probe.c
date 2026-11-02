#include "core_probe.h"
#include "orbis_modules.h"
#include <jni.h>
#include <ffi.h>
#include <stdint.h>
#include <string.h>

#define MEM(name) Java_org_lwjgl_system_MemoryAccessJNI_##name
#define STD(name) Java_org_lwjgl_system_libc_LibCStdlib_##name
#define STR(name) Java_org_lwjgl_system_libc_LibCString_##name
#define JNI(name) Java_org_lwjgl_system_JNI_##name
#define FFI(name) Java_org_lwjgl_system_libffi_LibFFI_##name
extern jint MEM(getPointerSize)(JNIEnv *, jclass);
extern jlong MEM(malloc)(JNIEnv *, jclass);
extern jlong MEM(free)(JNIEnv *, jclass);
extern jlong STD(nmalloc)(JNIEnv *, jclass, jlong);
extern jlong STD(ncalloc)(JNIEnv *, jclass, jlong, jlong);
extern jlong STD(nrealloc)(JNIEnv *, jclass, jlong, jlong);
extern void STD(nfree)(JNIEnv *, jclass, jlong);
extern jlong STD(naligned_1alloc)(JNIEnv *, jclass, jlong, jlong);
extern void STD(naligned_1free)(JNIEnv *, jclass, jlong);
#define DECLARE_MEMORY(name, Type) \
    extern Type MEM(nget##name)(JNIEnv *, jclass, jlong); \
    extern void MEM(nput##name)(JNIEnv *, jclass, jlong, Type)
DECLARE_MEMORY(Byte, jbyte); DECLARE_MEMORY(Short, jshort); DECLARE_MEMORY(Int, jint);
DECLARE_MEMORY(Long, jlong); DECLARE_MEMORY(Float, jfloat); DECLARE_MEMORY(Double, jdouble);
DECLARE_MEMORY(Address, jlong);
extern jlong STR(nmemset__JIJ)(JNIEnv *, jclass, jlong, jint, jlong);
extern jlong STR(nmemcpy__JJJ)(JNIEnv *, jclass, jlong, jlong, jlong);
extern jlong STR(nmemmove__JJJ)(JNIEnv *, jclass, jlong, jlong, jlong);
extern jlong JNI(invokePP__JJ)(JNIEnv *, jclass, jlong, jlong);
extern void JNI(invokePV__JJ)(JNIEnv *, jclass, jlong, jlong);
extern jint JNI(invokePPI__JIJJ)(JNIEnv *, jclass, jlong, jint, jlong, jlong);
extern jint FFI(FFI_1DEFAULT_1ABI)(JNIEnv *, jclass);
extern jlong FFI(nffi_1type_1sint64)(JNIEnv *, jclass);
extern jint FFI(nffi_1prep_1cif)(JNIEnv *, jclass, jlong, jint, jint, jlong, jlong);
extern void FFI(nffi_1call)(JNIEnv *, jclass, jlong, jlong, jlong, jlong);
extern jint Java_org_lwjgl_system_libffi_FFICIF_offsets(JNIEnv *, jclass, jlong);
#define PTR(p) ((jlong)(uintptr_t)(p))
static jint mixed(uintptr_t left, jint factor, uintptr_t right) {
    return *(const jint *)left * factor + *(const jint *)right;
}
static int64_t wide(int64_t left, int64_t right) { return left * 17 + right; }
int ps4j_lwjgl_core_probe(Ps4jLwjglReport *r, Ps4jLwjglStage stage, void *context) {
    unsigned char *p = NULL, *q = NULL;
    void *aligned = NULL, *invoked = NULL;
    const char *current = "not-started";
    if (!r) return -1;
    memset(r, 0, sizeof(*r)); r->schema = 1;
#define STEP(name) do { current = (name); if (stage) stage(current, context); } while (0)
#define REQUIRE(value) do { if (!(value)) goto failed; } while (0)
#define COMPLETE() (++r->completed_cases)
    STEP("lwjgl-pointer-width");
    r->pointer_bytes = MEM(getPointerSize)(NULL, NULL);
    REQUIRE(r->pointer_bytes == 8); COMPLETE();
    STEP("lwjgl-libc-allocate-calloc-reallocate");
    p = (unsigned char *)(uintptr_t)STD(nmalloc)(NULL, NULL, 64);
    q = (unsigned char *)(uintptr_t)STD(ncalloc)(NULL, NULL, 8, 8);
    REQUIRE(p && q);
    for (int i = 0; i < 64; ++i) { REQUIRE(q[i] == 0); p[i] = (unsigned char)(i ^ 0x5a); }
    unsigned char *resized = (unsigned char *)(uintptr_t)STD(nrealloc)(NULL, NULL, PTR(p), 4096);
    REQUIRE(resized); p = resized;
    for (int i = 0; i < 64; ++i) REQUIRE(p[i] == (unsigned char)(i ^ 0x5a));
    COMPLETE();
    STEP("lwjgl-seven-memory-types");
    MEM(nputByte)(NULL, NULL, PTR(p), -91); REQUIRE(MEM(ngetByte)(NULL, NULL, PTR(p)) == -91);
    MEM(nputShort)(NULL, NULL, PTR(p + 8), -19311); REQUIRE(MEM(ngetShort)(NULL, NULL, PTR(p + 8)) == -19311);
    MEM(nputInt)(NULL, NULL, PTR(p + 16), -123456789); REQUIRE(MEM(ngetInt)(NULL, NULL, PTR(p + 16)) == -123456789);
    MEM(nputLong)(NULL, NULL, PTR(p + 24), INT64_C(-7123456789012345678));
    REQUIRE(MEM(ngetLong)(NULL, NULL, PTR(p + 24)) == INT64_C(-7123456789012345678));
    MEM(nputFloat)(NULL, NULL, PTR(p + 32), -13.25f); REQUIRE(MEM(ngetFloat)(NULL, NULL, PTR(p + 32)) == -13.25f);
    MEM(nputDouble)(NULL, NULL, PTR(p + 40), 123456.125); REQUIRE(MEM(ngetDouble)(NULL, NULL, PTR(p + 40)) == 123456.125);
    MEM(nputAddress)(NULL, NULL, PTR(p + 48), PTR(q)); REQUIRE(MEM(ngetAddress)(NULL, NULL, PTR(p + 48)) == PTR(q));
    COMPLETE();
    STEP("lwjgl-aligned-allocation");
    aligned = (void *)(uintptr_t)STD(naligned_1alloc)(NULL, NULL, 64, 137);
    REQUIRE(aligned && ((uintptr_t)aligned & 63) == 0); COMPLETE();
    STEP("lwjgl-copy-overlap-set");
    STR(nmemset__JIJ)(NULL, NULL, PTR(q), 0x49, 64);
    STR(nmemcpy__JJJ)(NULL, NULL, PTR(p), PTR(q), 64);
    for (int i = 0; i < 64; ++i) REQUIRE(p[i] == 0x49);
    for (int i = 0; i < 16; ++i) p[i] = (unsigned char)i;
    STR(nmemmove__JJJ)(NULL, NULL, PTR(p + 4), PTR(p), 16);
    for (int i = 0; i < 16; ++i) REQUIRE(p[i + 4] == i);
    COMPLETE();
    STEP("lwjgl-generated-allocator-downcall");
    invoked = (void *)(uintptr_t)JNI(invokePP__JJ)(NULL, NULL, 127, MEM(malloc)(NULL, NULL));
    REQUIRE(invoked); memset(invoked, 0x75, 127);
    JNI(invokePV__JJ)(NULL, NULL, PTR(invoked), MEM(free)(NULL, NULL)); invoked = NULL;
    COMPLETE();
    STEP("lwjgl-generated-mixed-pointer-downcall");
    jint left = 37, right = -11;
    REQUIRE(JNI(invokePPI__JIJJ)(NULL, NULL, PTR(&left), -3, PTR(&right), PTR(&mixed)) == -122);
    COMPLETE();
    STEP("lwjgl-libffi-generated-cif-layout");
    jint offsets[7] = {0};
    REQUIRE(Java_org_lwjgl_system_libffi_FFICIF_offsets(NULL, NULL, PTR(offsets)) == sizeof(ffi_cif));
    REQUIRE(offsets[0] == offsetof(ffi_cif, abi) && offsets[1] == offsetof(ffi_cif, nargs)
        && offsets[2] == offsetof(ffi_cif, arg_types) && offsets[3] == offsetof(ffi_cif, rtype)
        && offsets[4] == offsetof(ffi_cif, bytes) && offsets[5] == offsetof(ffi_cif, flags));
    REQUIRE(FFI(FFI_1DEFAULT_1ABI)(NULL, NULL) == FFI_UNIX64); COMPLETE();
    STEP("lwjgl-libffi-generated-call");
    ffi_cif cif;
    ffi_type *type = (ffi_type *)(uintptr_t)FFI(nffi_1type_1sint64)(NULL, NULL);
    ffi_type *types[2] = {type, type};
    int64_t a = INT64_C(-123456789123), b = INT64_C(987654321234), output = 0;
    void *values[2] = {&a, &b};
    REQUIRE(FFI(nffi_1prep_1cif)(NULL, NULL, PTR(&cif), FFI_UNIX64, 2, PTR(type), PTR(types)) == FFI_OK);
    FFI(nffi_1call)(NULL, NULL, PTR(&cif), PTR(&wide), PTR(&output), PTR(values));
    REQUIRE(output == a * 17 + b); COMPLETE();
    STEP("lwjgl-orbis-path-and-handle-gates");
    REQUIRE(ps4j_lwjgl_module_open("libGL.so", NULL) == PS4J_LWJGL_INVALID_PATH);
    REQUIRE(ps4j_lwjgl_module_open("/app0/../lib.so", NULL) == PS4J_LWJGL_INVALID_PATH);
    REQUIRE(ps4j_lwjgl_module_path(-1, NULL, 0) == 0);
    COMPLETE();
    r->code = 0; r->detail = "Ten real LWJGL native wrapper/ABI cases passed; VM and callbacks untested";
    goto cleanup;
failed:
    r->code = r->completed_cases + 1; r->detail = current;
cleanup:
    if (invoked) JNI(invokePV__JJ)(NULL, NULL, PTR(invoked), MEM(free)(NULL, NULL));
    if (aligned) STD(naligned_1free)(NULL, NULL, PTR(aligned));
    if (p) STD(nfree)(NULL, NULL, PTR(p));
    if (q) STD(nfree)(NULL, NULL, PTR(q));
    return r->code;
}
