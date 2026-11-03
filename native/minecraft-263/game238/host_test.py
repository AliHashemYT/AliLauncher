"""AliLauncher by AliHashemYT. Real host JNI checks, explicit injected seams."""
import json,os,re,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-host238');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));header=Path(image['directory'])/'native-headers'
    flags=['-std=c++17','-O2','-g','-DPS4JVM_MUTATION_REFERENCE=1','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',header,'-I',ROOT/'native/nio-mutation-v2']
    objects=[]
    for name in ['mutation','mutation_jni','kernel_api','reference_fixture']:
        p=ROOT/'native/nio-mutation-v2'/(name+'.cpp');obj=out/(name+'.o');checked([LLVM/'clang++.exe',*flags,'-c',p,'-o',obj],'compile-host-mutation-'+name);objects.append(obj)
    exe=out/'filesystem-reference.exe';checked([LLVM/'clang++.exe','-static',*objects,'-o',exe],'link-host-mutation-reference')
    patch=out/'patch-java-base'
    for name in ['UnixFileAttributes','UnixFileKey','UnixException']:
        source=Path(image['directory'])/'classes/java.base/sun/nio/fs'/(name+'.class');dest=patch/'sun/nio/fs'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
    text=checked([exe,JDK.parent/'bin/server/jvm.dll',patch,out],'execute-six-real-Java25-JNI-bodies')
    match=re.search(r'NIO_MUTATION_REFERENCE_PASS native=(\d+) total=(\d+) fields=14 create=0 destroy=0',text);assert match,text[-1000:]
    component=json.loads((ROOT/'artifacts/minecraft263-components-v238.json').read_text(encoding='utf8'));jars={r['module']:r['jar'] for r in component['jars']}
    for jar in jars.values():assert bind(jar['path'])==jar
    native=Path(json.loads((ROOT/'artifacts/minecraft263-host-demo-v1.json').read_text(encoding='utf8'))['outputDirectory'])/'windows-natives'
    assert (native/'lwjgl.dll').is_file() and (native/'lwjgl_opengl.dll').is_file()
    fixture=out/'host-gl-scope.dll';checked([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'game238/host_gl_scope.cpp','-o',fixture],'compile-explicit-host-GL-scope-fixture')
    cp=os.pathsep.join(j['path'] for j in jars.values());classes=out/'classes';checked([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,HERE/'game238/OpenGL238Reference.java'],'compile-real-GL-Java-reference')
    text=checked([JDK/'java.exe','--enable-native-access=ALL-UNNAMED','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','-Dos.name=Orbis','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe','-Djava.library.path='+str(native),'-cp',str(classes)+os.pathsep+cp,'OpenGL238Reference',fixture],'execute-patched-Orbis-GL-Java-with-real-Windows-bindings')
    assert 'OPENGL238_HOST_REFERENCE_PASSED' in text
    report('minecraft263-host-checks-v238.json',dict(schema=1,status='host_JNI_and_library_bootstrap_checks_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,nativeFilesystemChecks=int(match[1]),totalFilesystemChecks=int(match[2]),sourceBuiltJava25AttributeFields=14,allSixMutationJniBodiesExecuted=True,actualWindowsFilesystemLifecycle=True,syscallBoundaryInjected=True,patchedOrbisJavaBranchExecuted=True,realWindowsLwjglAndGlFunctionAddresses=True,hostGlResolverFixtureUsed=True,unknownGlSymbolReturnedZero=True,missingGlContextRejected=True,physicalPs4Tested=False,ps4OpenGLContextVerified=False,ps4MinecraftTitleVerified=False))
if __name__=='__main__':main()
