"""Run the actual builtin JNI hook against typed injected VM/init outcomes.
This tests failure propagation on PC, not the upstream initializer or PS4 VM.
"""
from common import *
out=output('lwjgl343-builtin-reference');commands=[]
fixture=out/'hook_reference.c'
fixture.write_text(r'''
#include <jni.h>
#include <stdio.h>
#include <assert.h>
static int mode,calls,unloads;static jint returned;
jint JNICALL ali343_core_onload(JavaVM* vm,void* r){(void)vm;(void)r;++calls;return returned;}
void JNICALL ali343_core_onunload(JavaVM* vm,void* r){(void)vm;(void)r;++unloads;}
static jint JNICALL get_env(JavaVM* vm,void** e,jint version){
    (void)vm;assert(version==JNI_VERSION_1_8);
    *e=mode==2?NULL:(void*)1;return mode==1?JNI_EVERSION:JNI_OK;
}
extern jint JNICALL JNI_OnLoad_lwjgl(JavaVM*,void*);
extern void JNICALL JNI_OnUnload_lwjgl(JavaVM*,void*);
int main(void){
    struct JNIInvokeInterface_ api={0};api.GetEnv=get_env;JavaVM vm=&api;
    assert(JNI_OnLoad_lwjgl(NULL,NULL)==JNI_ERR&&calls==0);
    mode=1;assert(JNI_OnLoad_lwjgl(&vm,NULL)==JNI_ERR&&calls==0);
    mode=2;assert(JNI_OnLoad_lwjgl(&vm,NULL)==JNI_ERR&&calls==0);
    mode=0;returned=JNI_ERR;assert(JNI_OnLoad_lwjgl(&vm,NULL)==JNI_ERR&&calls==1);
    returned=JNI_VERSION_1_8;assert(JNI_OnLoad_lwjgl(&vm,NULL)==JNI_ERR&&calls==2);
    returned=JNI_VERSION_1_6;assert(JNI_OnLoad_lwjgl(&vm,NULL)==JNI_VERSION_1_8&&calls==3);
    JNI_OnUnload_lwjgl(&vm,NULL);assert(unloads==1);
    puts("ACTUAL_BUILTIN_HOOK_PC_OK cases=7 injected_VM_and_initializer=1");return 0;
}
''',encoding='utf8')
exe=out/'hook_reference.exe'
for c,label in [([LLVM/'clang.exe','-std=c11','-O2','-UNDEBUG','-Wall','-Wextra','-Werror',
    '-I',SOURCE/'src/java.base/share/native/include','-I',SOURCE/'src/java.base/unix/native/include',
    HERE/'lwjgl343/builtin_hook.c',fixture,'-o',exe],'compile-actual-hook'),([exe],'execute-injected-failure-cases')]:
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path']
assert 'cases=7' in Path(commands[-1]['log']['path']).read_text(encoding='utf8')
report('lwjgl343-builtin-reference-v1.json',dict(schema=1,status='PC_actual_builtin_hook_failure_propagation_passed',commands=commands,
    source=bind(HERE/'lwjgl343/builtin_hook.c'),fixture=bind(fixture),vmAndInitializerInjected=True,actualPs4VmTested=False))
