#pragma once
#ifdef __cplusplus
extern "C" {
#endif
typedef void (*Ps4jLwjglStage)(const char *, void *);
typedef struct {
    int schema;
    int code;
    int completed_cases;
    int pointer_bytes;
    int callbacks_tested;
    int jni_vm_tested;
    const char *detail;
} Ps4jLwjglReport;
/* Directly invokes the real generated native wrapper functions. The functions
 * tested do not dereference JNIEnv. Passing these tests is wrapper/ABI evidence,
 * not Java/JNI initialization or GLFW/OpenAL evidence. */
int ps4j_lwjgl_core_probe(Ps4jLwjglReport *, Ps4jLwjglStage, void *);
#ifdef __cplusplus
}
#endif
