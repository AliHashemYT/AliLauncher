"""Execute actual25 JNI field writes on a desktop25 VM with injected OS stat."""
from common import *
import importlib.util,shutil
verify_sources();out=output('java25-nio-reference');commands=[]
spec=importlib.util.spec_from_file_location('old_metadata_reference',ROOT/'native/libnio/test-metadata.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
fixture=old.FIXTURE
start=fixture.index(' Ps4NioMetadataReport console=');end=fixture.index(' const int native_checks=tests;',start)
fixture=fixture[:start]+' fault=0;\n'+fixture[end:]
# Actual STATIC_BUILD DEF_JNI_OnLoad wrapper returns1.8 after invoking the
# unchanged dynamic hook (which itself checks/returns1.2).
fixture=fixture.replace(' Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,0,attrs);\n exception(env,"java/lang/IllegalStateException");',
    ' check(Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,0,attrs)==EINVAL && !env->ExceptionCheck(),"uninitialized25 returns errno");')
fixture=fixture.replace(' fault=1;Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs);\n exception(env,"sun/nio/fs/UnixException",ENOENT);',
    ' fault=1;check(Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs)==ENOENT && !env->ExceptionCheck(),"missing25 stat returns errno, no thrown exception");')
fixture=fixture.replace(' fault=0;calls=0;Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs);',
    ' fault=0;calls=0;check(Java_sun_nio_fs_UnixNativeDispatcher_stat0(env,nullptr,reinterpret_cast<jlong>("/a"),attrs)==0,"successful25 stat returns zero");')
fixture=fixture.replace(' env->DeleteLocalRef(text);env->DeleteLocalRef(attrs);env->DeleteLocalRef(clazz);',
    ' check(Java_sun_nio_fs_UnixNativeDispatcher_fchmodatNoFollowSupported0(env,nullptr)==JNI_FALSE,"no unsupported nofollow capability");\n env->DeleteLocalRef(text);env->DeleteLocalRef(attrs);env->DeleteLocalRef(clazz);')
(out/'fixture.cpp').write_text(fixture,encoding='utf8')
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
headers=Path(image['directory'])/'native-headers';patch=out/'patch-java-base'
for name in ['UnixFileAttributes','UnixFileKey','UnixException']:
    source=Path(image['directory'])/'classes/java.base/sun/nio/fs'/(name+'.class')
    dest=patch/'sun/nio/fs'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
includes=[JDK.parent/'include',JDK.parent/'include/win32',headers,ROOT/'native/libnio',
    SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/windows/native/libjava',
    SOURCE/'src/hotspot/share/include',SOURCE/'src/hotspot/os/windows/include']
flags=['-O2','-DPS4JVM_NIO_REFERENCE=1','-DSTATIC_BUILD=1','-DLIBRARY_NAME=nio_reference']
for p in includes:flags+=['-I',p]
objects=[]
def checked(c,name):
    r=run(c,out,name);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
sources=[ROOT/'native/libnio/orbis_metadata.cpp',HERE/'java25_nio.cpp',SOURCE/'src/java.base/share/native/libnio/nio_util.c',out/'fixture.cpp']
for src in sources:
    obj=out/(src.stem+'.o');cxx=src.suffix=='.cpp'
    checked([LLVM/('clang++.exe' if cxx else 'clang.exe'),'-std='+('c++17' if cxx else 'c11'),*flags,'-c',src,'-o',obj],'compile-'+src.stem);objects.append(obj)
exe=out/'fixture.exe';checked([LLVM/'clang++.exe',*objects,'-static-libstdc++','-static-libgcc','-o',exe],'link')
env=dict(os.environ);env['PATH']=str(JDK)+os.pathsep+str(LLVM)+os.pathsep+env['PATH']
for k in ['JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']:env.pop(k,None)
p=subprocess.run([str(exe),str(JDK/'server/jvm.dll'),str(patch)],env=env,capture_output=True,text=True,timeout=90)
log=out/'execute.log';log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(exitCode=p.returncode,log=bind(log)))
assert p.returncode==0 and 'NIO_REFERENCE_PASS' in p.stdout,str(log)
report('java25-nio-reference-v1.json',dict(schema=1,status='PC_actual_Java25_JNI_metadata_adapter_passed_with_injected_kernel_stat',
    directory=str(out),commands=commands,execution=p.stdout.strip(),sourceBuiltAttributeClasses=[bind(p) for p in patch.rglob('*.class')],
    sourceInputs=[bind(p) for p in sources],stat25ReturnsErrnoVerified=True,cwdUnsupportedRejected=True,
    fieldWritesExecutedOnActualDesktopJvm25=True,physicalPs4NioVerified=False,osStatInjected=True))
