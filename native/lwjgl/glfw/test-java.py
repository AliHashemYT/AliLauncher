"""Exercise actual Java GLFW callbacks with official desktop core JNI and Mesa."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE='''import org.lwjgl.glfw.Ps4JavaGlfwProbe;
public final class GlfwReference {
 static volatile int result;static volatile Throwable failure;
 public static void main(String[] args)throws Exception{
  for(int i=0;i<2;i++){result=0;failure=null;Thread t=new Thread(()->{try{result=Ps4JavaGlfwProbe.run(args[0]);}catch(Throwable e){failure=e;}});
   t.start();t.join(60000);if(t.isAlive())throw new AssertionError("timeout");if(failure!=null)throw new AssertionError(failure);if(result!=511)throw new AssertionError("partial GLFW result");}
  System.out.println("GLFW_JAVA_PASS result=511 workers=2");
 }
}'''
def main():
    out=Path('D:/PS4-Java-Builds/glfw-java-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH'];env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('GLFW Java reference failed: '+str(log))
        return p.stdout
    bind(__file__);java=read(ROOT/'artifacts/glfw-java-port-build.json');provider=read(ROOT/'artifacts/glfw-provider-build.json');native=read(ROOT/'artifacts/glfw34-native-build.json');host=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json');glhost=read(ROOT/'artifacts/lwjgl-opengl-desktop-reference.json')
    for report in (java,provider,host):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    matches=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl/lwjgl/3.3.1').glob('*/*natives-windows.jar'))
    if len(matches)!=1:raise ValueError('Official core desktop JNI absent')
    official=matches[0]
    bind(official)
    # This cache encodes SHA-1 as an integer and omits leading zeroes.
    expected=official.parent.name.zfill(40)
    if hashlib.sha1(official.read_bytes()).hexdigest()!=expected:
        # Preserve the cache; use a newly downloaded checksum-verified official
        # native artifact for this reference instead of trusting altered bytes.
        import urllib.request
        url='https://libraries.minecraft.net/org/lwjgl/lwjgl/3.3.1/lwjgl-3.3.1-natives-windows.jar'
        if len(expected)!=40 or any(c not in '0123456789abcdef' for c in expected):raise ValueError('Malformed Maven checksum')
        with urllib.request.urlopen(url,timeout=30) as response:raw=response.read(4*1024*1024+1)
        if len(raw)>4*1024*1024 or hashlib.sha1(raw).hexdigest()!=expected:raise ValueError('Downloaded core JNI identity mismatch')
        official=out/'lwjgl-3.3.1-natives-windows.jar';official.write_bytes(raw);bind(official)
    with zipfile.ZipFile(official) as jar:
        names=[n for n in jar.namelist() if n.endswith('/lwjgl.dll') or n=='lwjgl.dll']
        if len(names)!=1:raise ValueError('Ambiguous official JNI library')
        (out/'lwjgl.dll').write_bytes(jar.read(names[0]));bind(out/'lwjgl.dll')
    private=Path(native['outputDirectory'])/'source';obj=out/'glfw_provider.o'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-I',private/'include','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include','-I',b.JDK/'include','-I',b.JDK/'include/win32','-c',provider['source']['path'],'-o',obj],'compile-host-provider');bind(obj)
    input_obj=out/'input_bridge.o'
    run([b.LLVM/'clang.exe','-std=gnu11','-O2','-I',private/'src','-I',b.JDK/'include','-I',b.JDK/'include/win32','-c',provider['inputSource']['path'],'-o',input_obj],'compile-host-input-bridge');bind(input_obj)
    # Reuse the recorded real GLFW C objects and OSMesa import library.
    host_objects=[row['command'][row['command'].index('-o')+1] for row in host['commands'] if Path(row['command'][0]).name=='clang.exe' and '-c' in row['command']]
    imports=next(row['command'][row['command'].index('-l')+1] for row in host['commands'] if row['command'][0].endswith('llvm-dlltool.exe'))
    for file in (*host_objects,imports):bind(file)
    dll=out/'lwjgl_glfw.dll';run([b.LLVM/'clang.exe','-shared','-static',obj,input_obj,*host_objects,imports,'-o',dll],'link-glfw-provider');bind(dll)
    original_gl=Path(glhost['outputDirectory'])/'lwjgl_opengl.dll';bind(original_gl)
    import shutil;shutil.copyfile(original_gl,out/'lwjgl_opengl.dll');bind(out/'lwjgl_opengl.dll')
    fixture=out/'GlfwReference.java';fixture.write_text(FIXTURE);bind(fixture);classes=out/'classes';classes.mkdir()
    cp=os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],java['jar']['path']))
    run([b.JDK/'bin/javac.exe','--release','17','-cp',cp,'-d',classes,fixture],'compile-reference')
    output=run([b.JDK/'bin/java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.opengl.explicitInit=true',
        '-Djava.library.path='+str(out),'-cp',str(classes)+os.pathsep+cp,'GlfwReference',Path(java['jar']['path']).as_posix()],'execute-real-java-glfw')
    if 'GLFW_JAVA_PASS result=511 workers=2' not in output:raise ValueError('Actual GLFW Java result absent')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_java_glfw','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'actualResult':511,'workerRuns':2,
        'realNativeToJavaErrorResizeAndCursorCallbacks':True,'officialDesktopCoreJniUsed':True,'sourceBuiltGlfwProviderUsed':True,'injectedSuccessJava':False,
        'consoleTested':False,'javaGlfwVerified':False,'controllerEventsImplemented':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Actual GLFW 3.4 C APIs via the LWJGL 3.3.1 Java derivative, official Windows core JNI/libffi, genuine OSMesa rendering and callbacks. Not Orbis callback or PS4 device evidence.'}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-desktop-reference.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'result':511,'workers':2,'report':str(target)}))
if __name__=='__main__':main()
