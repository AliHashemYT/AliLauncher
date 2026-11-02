// Build only when a real Java 17 libjvm and JNI headers exist for the target.
#include <jni.h>
#include <cstdio>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    if (argc < 2 || argc > 3) { std::fprintf(stderr, "Usage: embed_probe class-directory [jni-library]\n"); return 2; }
    std::string classpath = std::string("-Djava.class.path=") + argv[1];
    JavaVMOption options[2]{};
    options[0].optionString = classpath.data();
    options[1].optionString = const_cast<char*>("-Xmx256m");
    JavaVMInitArgs init{};
    init.version = JNI_VERSION_1_8; init.nOptions = 2; init.options = options; init.ignoreUnrecognized = JNI_FALSE;
    JavaVM* vm = nullptr; JNIEnv* env = nullptr;
    const jint code = JNI_CreateJavaVM(&vm, reinterpret_cast<void**>(&env), &init);
    if (code != JNI_OK) { std::fprintf(stderr, "JNI_CreateJavaVM failed: %ld\n", static_cast<long>(code)); return 1; }
    jclass probe = env->FindClass("RuntimeProbe");
    jmethodID method = probe ? env->GetStaticMethodID(probe, "main", "([Ljava/lang/String;)V") : nullptr;
    jclass stringClass = env->FindClass("java/lang/String");
    jobjectArray args = stringClass ? env->NewObjectArray(argc == 3 ? 2 : 0, stringClass, nullptr) : nullptr;
    if (argc == 3 && args) {
        env->SetObjectArrayElement(args, 0, env->NewStringUTF("--jni"));
        env->SetObjectArrayElement(args, 1, env->NewStringUTF(argv[2]));
    }
    if (method && args) env->CallStaticVoidMethod(probe, method, args);
    bool failed = !method || !args || env->ExceptionCheck();
    if (env->ExceptionCheck()) env->ExceptionDescribe();
    const jint shutdown = vm->DestroyJavaVM();
    return failed || shutdown != JNI_OK ? 1 : 0;
}
