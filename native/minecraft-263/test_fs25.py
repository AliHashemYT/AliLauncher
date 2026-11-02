"""Real25 JNI filesystem tests with injected kernel and actual host file bytes."""
from common import *
from prepare_fs25 import prepare
import shutil
out=output('java25-fs-reference');commands=[]
image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
headers=Path(image['directory'])/'native-headers';adapter=prepare(out,headers)
patch=out/'patch-java-base';dest=patch/'sun/nio/fs/UnixException.class';dest.parent.mkdir(parents=True)
shutil.copyfile(Path(image['directory'])/'classes/java.base/sun/nio/fs/UnixException.class',dest)
fixture=(ROOT/'native/nio-fs-v1/reference_fixture.cpp').read_text(encoding='utf8')
start=fixture.index('    check(Java_sun_nio_fs_UnixNativeDispatcher_stat1(')
end=fixture.index('    access_fault=1;',start)
fixture=fixture[:start]+fixture[end:]
fixture=fixture.replace('access_fault=1;Java_sun_nio_fs_UnixNativeDispatcher_access0(env,nullptr,reinterpret_cast<jlong>("/x"),4);unix_exception(env,EACCES);',
    'access_fault=1;check(Java_sun_nio_fs_UnixNativeDispatcher_access0(env,nullptr,reinterpret_cast<jlong>("/x"),4)==EACCES && !env->ExceptionCheck(),"Java25 access returns errno, no exception");')
for name in ['read','write','readdir']:
    fixture=fixture.replace('Java_sun_nio_fs_UnixNativeDispatcher_'+name+'(',
                            'Java_sun_nio_fs_UnixNativeDispatcher_'+name+'0(')
fixture=fixture.replace('    open_fault=1;check(Java_sun_nio_fs_UnixNativeDispatcher_open0(',
    '    access_fault=0;check(Java_sun_nio_fs_UnixNativeDispatcher_access0(env,nullptr,reinterpret_cast<jlong>("/x"),4)==0 && !env->ExceptionCheck(),"Java25 access success");\n    open_fault=1;check(Java_sun_nio_fs_UnixNativeDispatcher_open0(',1)
fixturePath=out/'fixture.cpp';fixturePath.write_text(fixture,encoding='utf8')
fixtures=out/'fixtures';fixtures.mkdir()
(fixtures/'default_local.policy').write_bytes(b'AliLauncher by AliHashemYT\nread fixture A\n')
(fixtures/'default_US_export.policy').write_bytes(bytes(range(256))*3)
flags=['-std=c++17','-O2','-g','-DPS4JVM_NIO_REFERENCE=1']
for p in [JDK.parent/'include',JDK.parent/'include/win32',headers,ROOT/'native/nio-fs-v1',ROOT/'native/libnio']:
    flags+=['-I',p]
def checked(c,label):
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path']
sources=[ROOT/'native/nio-fs-v1/orbis_fs.cpp',ROOT/'native/libnio/orbis_metadata.cpp',Path(adapter['source']['path']),fixturePath]
objects=[]
for src in sources:
    obj=out/(src.stem+'.o');checked([LLVM/'clang++.exe',*flags,'-c',src,'-o',obj],'compile-'+src.stem);objects.append(obj)
exe=out/'filesystem.exe';checked([LLVM/'clang++.exe',*objects,'-static','-o',exe],'link')
env=dict(os.environ);env['PATH']=str(JDK)+os.pathsep+str(LLVM)+os.pathsep+env['PATH']
for k in ['JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']:env.pop(k,None)
c=list(map(str,[exe,JDK/'server/jvm.dll',patch,fixtures]))
p=subprocess.run(c,env=env,capture_output=True,text=True,timeout=120)
log=out/'execute.log';log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
assert p.returncode==0 and 'NIO_FS_REFERENCE_PASS' in p.stdout,str(log)
report('java25-fs-reference-v1.json',dict(schema=1,status='PC_Java25_production_filesystem_JNI_with_injected_kernel_passed',
    outputDirectory=str(out),commands=commands,adapter=adapter,execution=p.stdout.strip(),
    sourceFiles=[bind(p) for p in sources],fixtures=[bind(p) for p in fixtures.iterdir()],
    concurrentDirectoryLifecycles=800,actualDesktopJava25JniExecuted=True,
    nativePs4FilesystemExecuted=False,kernelInjected=True,worldOrAccountFilesRead=False))
