#include "jvm_runner.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ARGUMENT_LIMIT 256
#define TEXT_LIMIT 65536

static void mark(Ps4jJvmStage stage, void* context, const char* name) {
    if (stage) stage(name, context);
}
static void initialize(Ps4jJvmReport* report) {
    memset(report, 0, sizeof(*report));
    report->schema = 1;
}
static int bounded(const char* text) {
    if (!text) return 0;
    return strnlen(text, TEXT_LIMIT + 1) <= TEXT_LIMIT;
}
/* Decode strict UTF-8 to JNI's UTF-16 without NewStringUTF's modified-UTF-8 trap. */
static int decode(const char* text, jchar* output, jsize* length) {
    const unsigned char* data = (const unsigned char*)text;
    size_t bytes = strlen(text), i = 0;
    jsize used = 0;
    while (i < bytes) {
        unsigned cp = data[i++], minimum = 0;
        int remaining = 0;
        if (cp < 0x80) { }
        else if (cp >= 0xc2 && cp <= 0xdf) { cp &= 0x1f; remaining = 1; minimum = 0x80; }
        else if (cp >= 0xe0 && cp <= 0xef) { cp &= 0x0f; remaining = 2; minimum = 0x800; }
        else if (cp >= 0xf0 && cp <= 0xf4) { cp &= 7; remaining = 3; minimum = 0x10000; }
        else return 0;
        if ((size_t)remaining > bytes - i) return 0;
        while (remaining--) {
            unsigned next = data[i++];
            if ((next & 0xc0) != 0x80) return 0;
            cp = (cp << 6) | (next & 0x3f);
        }
        if (cp < minimum || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return 0;
        if (cp >= 0x10000) {
            cp -= 0x10000;
            if (output) { output[used] = (jchar)(0xd800 + (cp >> 10)); output[used + 1] = (jchar)(0xdc00 + (cp & 0x3ff)); }
            used += 2;
        } else {
            if (output) output[used] = (jchar)cp;
            used++;
        }
    }
    *length = used;
    return 1;
}
static int valid(const Ps4jJvmRequest* request) {
    int i;
    if (!request || !bounded(request->class_path) || !request->class_path[0] ||
        !bounded(request->main_class) || !request->main_class[0] ||
        request->heap_mb < 32 || request->heap_mb > 4096 ||
        request->argument_count < 0 || request->argument_count > ARGUMENT_LIMIT ||
        (request->argument_count && !request->arguments) ||
        (request->java_home && !bounded(request->java_home))) return 0;
#ifdef __ORBIS__
    if (!request->exit_hook) return 0;
#endif
    for (i = 0; request->main_class[i]; i++) {
        unsigned char ch = (unsigned char)request->main_class[i];
        if (!((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') ||
              (ch >= '0' && ch <= '9') || ch == '_' || ch == '$' || ch == '/')) return 0;
    }
    for (i = 0; i < request->argument_count; i++) {
        jsize length = 0;
        if (!bounded(request->arguments[i]) || !decode(request->arguments[i], NULL, &length)) return 0;
    }
    return 1;
}
static char* option(const char* prefix, const char* value) {
    size_t left = strlen(prefix), right = strlen(value);
    char* result = malloc(left + right + 1);
    if (result) { memcpy(result, prefix, left); memcpy(result + left, value, right + 1); }
    return result;
}
static int java17(JNIEnv* env) {
    int passed = 0;
    jclass system = (*env)->FindClass(env, "java/lang/System");
    jmethodID property = system ? (*env)->GetStaticMethodID(env, system, "getProperty", "(Ljava/lang/String;)Ljava/lang/String;") : NULL;
    jstring key = property ? (*env)->NewStringUTF(env, "java.specification.version") : NULL;
    jstring result = key ? (jstring)(*env)->CallStaticObjectMethod(env, system, property, key) : NULL;
    if (result && !(*env)->ExceptionCheck(env)) {
        const char* version = (*env)->GetStringUTFChars(env, result, NULL);
        if (version) { passed = strcmp(version, "17") == 0; (*env)->ReleaseStringUTFChars(env, result, version); }
    }
    if (result) (*env)->DeleteLocalRef(env, result);
    if (key) (*env)->DeleteLocalRef(env, key);
    if (system) (*env)->DeleteLocalRef(env, system);
    return passed;
}

int ps4j_jvm_run_main(Ps4jCreateJavaVm create_vm, const Ps4jJvmRequest* request,
                     Ps4jJvmReport* report, Ps4jJvmStage stage, void* context) {
    JavaVMOption options[4] = {{0}};
    JavaVMInitArgs init = {0};
    JavaVM* vm = NULL;
    JNIEnv* env = NULL;
    jobjectArray arguments = NULL;
    jclass main_class = NULL, string_class = NULL;
    jmethodID main_method = NULL;
    char heap[32];
    char* home_option = NULL;
    int count = 2, i, frame = 0;
    if (!report) return PS4J_JVM_INVALID_REQUEST;
    initialize(report);
    if (!create_vm || !valid(request)) return report->failure = PS4J_JVM_INVALID_REQUEST;
    mark(stage, context, "jvm.options");
    options[0].optionString = option("-Djava.class.path=", request->class_path);
    snprintf(heap, sizeof(heap), "-Xmx%dm", request->heap_mb);
    options[1].optionString = heap;
    if (request->java_home) { home_option = option("-Djava.home=", request->java_home); options[count++].optionString = home_option; }
    if (!options[0].optionString || (request->java_home && !home_option)) {
        free(options[0].optionString); free(home_option);
        return report->failure = PS4J_JVM_ALLOCATION_FAILED;
    }
    if (request->exit_hook) {
        options[count].optionString = "exit";
        options[count++].extraInfo = (void*)request->exit_hook;
        report->exit_hook_registered = 1;
    }
    init.version = JNI_VERSION_1_8;
    init.nOptions = count; init.options = options; init.ignoreUnrecognized = JNI_FALSE;
    mark(stage, context, "jvm.create");
    report->create_attempted = 1;
    report->create_code = create_vm(&vm, (void**)&env, &init);
    free(options[0].optionString); free(home_option);
    if (report->create_code != JNI_OK || !vm || !env) return report->failure = PS4J_JVM_CREATE_FAILED;
    report->vm_created = 1;
    mark(stage, context, "jvm.verify-java17");
    frame = (*env)->PushLocalFrame(env, 16) == JNI_OK;
    if (!frame) { report->failure = PS4J_JVM_ALLOCATION_FAILED; goto destroy; }
    report->java17_verified = java17(env);
    if (!report->java17_verified) { report->failure = PS4J_JVM_JAVA17_REQUIRED; goto destroy; }
    mark(stage, context, "jvm.resolve-main");
    main_class = (*env)->FindClass(env, request->main_class);
    main_method = main_class ? (*env)->GetStaticMethodID(env, main_class, "main", "([Ljava/lang/String;)V") : NULL;
    if (!main_method || (*env)->ExceptionCheck(env)) { report->failure = PS4J_JVM_MAIN_NOT_FOUND; goto destroy; }
    string_class = (*env)->FindClass(env, "java/lang/String");
    arguments = string_class ? (*env)->NewObjectArray(env, request->argument_count, string_class, NULL) : NULL;
    if (!arguments) { report->failure = PS4J_JVM_ARGUMENT_FAILED; goto destroy; }
    mark(stage, context, "jvm.arguments");
    for (i = 0; i < request->argument_count; i++) {
        jsize length;
        jchar* chars;
        jstring text;
        decode(request->arguments[i], NULL, &length);
        chars = malloc(((size_t)length + 1) * sizeof(jchar));
        if (!chars) { report->failure = PS4J_JVM_ALLOCATION_FAILED; goto destroy; }
        decode(request->arguments[i], chars, &length);
        text = (*env)->NewString(env, chars, length);
        memset(chars, 0, ((size_t)length + 1) * sizeof(jchar));
        free(chars);
        if (!text) { report->failure = PS4J_JVM_ARGUMENT_FAILED; goto destroy; }
        (*env)->SetObjectArrayElement(env, arguments, i, text);
        (*env)->DeleteLocalRef(env, text);
        if ((*env)->ExceptionCheck(env)) { report->failure = PS4J_JVM_ARGUMENT_FAILED; goto destroy; }
    }
    mark(stage, context, "jvm.main");
    report->main_called = 1;
    (*env)->CallStaticVoidMethod(env, main_class, main_method, arguments);
    report->main_returned = 1;
    if ((*env)->ExceptionCheck(env)) report->failure = PS4J_JVM_MAIN_EXCEPTION;
destroy:
    /* Exception text may contain account arguments. Report only a failure code. */
    if ((*env)->ExceptionCheck(env)) (*env)->ExceptionClear(env);
    if (frame) (*env)->PopLocalFrame(env, NULL);
    mark(stage, context, "jvm.destroy");
    report->destroy_code = (*vm)->DestroyJavaVM(vm);
    if (report->destroy_code != JNI_OK && report->failure == PS4J_JVM_OK) report->failure = PS4J_JVM_DESTROY_FAILED;
    mark(stage, context, "jvm.finished");
    return report->failure;
}
