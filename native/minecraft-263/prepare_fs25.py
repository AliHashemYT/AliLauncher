"""Recompile the established Orbis filesystem JNI against real25 contracts."""
from common import *
import importlib.util,re
def prepare(out,headers):
    spec=importlib.util.spec_from_file_location('java25_source_helpers',ROOT/'native/openjdk/prepare-source.py')
    h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    source=ROOT/'native/nio-fs-v1/orbis_fs_jni.cpp';text=source.read_text(encoding='utf8')
    # Removed upstream in25; never publish obsolete JNI methods as supported.
    for signature in ['extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_stat1(',
                      'extern "C" JNIEXPORT jboolean JNICALL Java_sun_nio_fs_UnixNativeDispatcher_exists0(']:
        old=h.extract_function(text,signature);text=text.replace(old,'',1)
    old=h.extract_function(text,'extern "C" JNIEXPORT void JNICALL Java_sun_nio_fs_UnixNativeDispatcher_access0(')
    text=text.replace(old,'''extern "C" JNIEXPORT jint JNICALL Java_sun_nio_fs_UnixNativeDispatcher_access0(JNIEnv*, jclass, jlong address, jint mode) {
    // Java25 returns errno; Java17 threw UnixException from a void method.
    return ps4jvm_fs_access(path(address), mode);
}''',1)
    for name in ['read','write','readdir']:
        text=text.replace('Java_sun_nio_fs_UnixNativeDispatcher_'+name+'(',
                          'Java_sun_nio_fs_UnixNativeDispatcher_'+name+'0(')
    # The original file's local quoted orbis_fs.h is in a different directory.
    text=text.replace('#include "../libnio/orbis_metadata.h"','#include "orbis_metadata.h"')
    dest=out/'java25_fs_jni.cpp';dest.write_text(text,encoding='utf8')
    generated=(headers/'sun_nio_fs_UnixNativeDispatcher.h').read_text(encoding='utf8')
    declarations=dict(re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)',generated))
    expected={'access0':'(JI)I','open0':'(JII)I','close0':'(I)V','read0':'(IJI)I','write0':'(IJI)I',
              'opendir0':'(J)J','readdir0':'(J)[B','closedir':'(J)V'}
    for name,descriptor in expected.items():assert declarations.get(name)==descriptor,(name,declarations.get(name))
    return dict(source=bind(dest),origin=bind(source),java25Descriptors=expected,
        generatedHeader=bind(headers/'sun_nio_fs_UnixNativeDispatcher.h'),accessReturnsErrno=True,
        renamedReadWriteReaddir=True,java17VmObjectsReused=0)
