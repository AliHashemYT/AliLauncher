"""Compile a bounded, static GLFW symbol provider with the actual JNI ABI."""
from datetime import datetime,timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/glfw-provider')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW provider build failed '+str(log))
        return p.stdout
    bind(__file__);native=read(ROOT/'artifacts/glfw34-native-build.json');java=read(ROOT/'artifacts/glfw-java-port-build.json')
    for report in (native,java):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    # The public header gates four Vulkan declarations on external Vulkan
    # headers. This provider only takes their genuine linked addresses and never
    # calls them; use opaque symbol aliases, as the static JNI registry does.
    opaque={'glfwCreateWindowSurface','glfwGetInstanceProcAddress','glfwGetPhysicalDevicePresentationSupport','glfwInitVulkanLoader'}
    aliases={name:'opaque_glfw_'+str(i) for i,name in enumerate(sorted(opaque))}
    declarations=''.join('extern void '+alias+'(void) __asm__("'+name+'");\n' for name,alias in aliases.items())
    rows=''.join('    {"'+name+'",(void*)(uintptr_t)&'+aliases.get(name,name)+'},\n' for name in native['exports'])
    text='''/* Project static function provider; addresses are genuine GLFW implementations. */
#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#define GLFW_EXPOSE_NATIVE_EGL
#define GLFW_EXPOSE_NATIVE_OSMESA
#include <GLFW/glfw3native.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>
static const unsigned char module_token;
'''+declarations+'''
struct Entry { const char* name;void* address; };
static const struct Entry entries[]={
'''+rows+'''};
JNIEXPORT jint JNICALL JNI_OnLoad_lwjgl_glfw(JavaVM* vm,void* reserved) {
    (void)reserved;JNIEnv* env=NULL;
    return vm && (*vm)->GetEnv(vm,(void**)&env,JNI_VERSION_1_8)==JNI_OK && env ? JNI_VERSION_1_8 : JNI_ERR;
}
#ifndef __ORBIS__
JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM* vm,void* reserved) { return JNI_OnLoad_lwjgl_glfw(vm,reserved); }
#endif
JNIEXPORT jlong JNICALL Java_org_lwjgl_glfw_OrbisGlfwLibrary_moduleHandle(JNIEnv* env,jclass type) {
    (void)env;(void)type;return (jlong)(uintptr_t)&module_token;
}
JNIEXPORT jlong JNICALL Java_org_lwjgl_glfw_OrbisGlfwLibrary_lookup(JNIEnv* env,jclass type,jlong handle,jlong pointer) {
    (void)env;(void)type;
    if((uintptr_t)handle!=(uintptr_t)&module_token || !pointer)return 0;
    const char* name=(const char*)(uintptr_t)pointer;size_t length=strnlen(name,128);
    if(length<5 || length==128 || strncmp(name,"glfw",4))return 0;
    for(size_t i=4;i<length;++i)if(!((name[i]>='a'&&name[i]<='z')||(name[i]>='A'&&name[i]<='Z')||(name[i]>='0'&&name[i]<='9')))return 0;
    size_t first=0,last=sizeof(entries)/sizeof(entries[0]);
    while(first<last){size_t middle=first+(last-first)/2;int order=strcmp(name,entries[middle].name);
        if(order<0)last=middle;else if(order>0)first=middle+1;else return (jlong)(uintptr_t)entries[middle].address;}
    return 0;
}
'''
    source=out/'glfw_provider.c';source.write_text(text);bind(source)
    private=Path(native['outputDirectory'])/'source';obj=out/'glfw_provider.o';dep=out/'glfw_provider.d'
    command=[b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-D__ORBIS__=1',
        '-isysroot',b.SDK,'-isystem',b.SDK/'include','-I',private/'include','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include',
        '-I',ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include','-I',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include','-MD','-MF',dep,'-c',source,'-o',obj]
    run(command,'compile-provider')
    for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
        path=Path(token.replace('\\ ',' '))
        if path.is_file():bind(path)
    bind(obj)
    input_source=ROOT/'native/lwjgl/glfw/input_bridge.c';bind(input_source);input_obj=out/'input_bridge.o'
    input_command=list(command);input_command[input_command.index('-c')+1]=str(input_source);input_command[input_command.index('-o')+1]=str(input_obj)
    input_command[input_command.index('-MF')+1]=str(out/'input_bridge.d');input_command[1:1]=['-I',str(private/'src')]
    run(input_command,'compile-input-bridge');bind(input_obj)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_orbis_glfw_jni_provider','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'source':b.binding(source),'object':b.binding(obj),'inputSource':b.binding(input_source),'inputObject':b.binding(input_obj),'nativeBuild':b.binding(ROOT/'artifacts/glfw34-native-build.json'),'javaBuild':b.binding(ROOT/'artifacts/glfw-java-port-build.json'),
        'exportNames':native['exports'],'expectedNewBindings':['JNI_OnLoad_lwjgl_glfw','Java_org_lwjgl_glfw_OrbisGlfwLibrary_moduleHandle','Java_org_lwjgl_glfw_OrbisGlfwLibrary_lookup','Java_org_lwjgl_glfw_OrbisGlfwLibrary_dispatchCursorEvent'],
        'consoleTested':False,'javaGlfwVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw-provider-build.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'report':str(target)}))
if __name__=='__main__':main()
