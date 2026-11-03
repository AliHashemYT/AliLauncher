/* AliLauncher — created and maintained by AliHashemYT.
 * Original JNI adapter; upstream net_util.c retains its copyright and license.
 * Invoke the real dynamic body so its version/error result is not discarded
 * by DEF_JNI_OnLoad's static wrapper, which always returns JNI_VERSION_1_8.
 */
JNIEXPORT jint JNICALL JNI_OnLoad_net(JavaVM* vm, void* reserved) {
    JNIEnv* env = NULL;
    if (!vm || (*vm)->GetEnv(vm, (void**)&env, JNI_VERSION_1_8) != JNI_OK || !env)
        return JNI_ERR;
    jint version = JNI_OnLoad_dynamic_net(vm, reserved);
    return version == JNI_VERSION_1_2 && !(*env)->ExceptionCheck(env)
        ? JNI_VERSION_1_8 : JNI_ERR;
}
