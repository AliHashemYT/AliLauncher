"""Execute the unchanged Java OpenGL probe against real desktop Mesa/JNI."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
FIXTURE='''
import org.lwjgl.opengl.Ps4JavaGLProbe;
import org.lwjgl.system.Ps4LwjglJavaProbe;
public final class GLReference {
    static volatile int result;
    static volatile Throwable failure;
    public static void main(String[] args) throws Exception {
        if(Ps4LwjglJavaProbe.runCore(args[0])!=255) throw new AssertionError("core prerequisite");
        boolean expectedFailure=!"success".equals(args[2]);
        for(int i=0;i<(expectedFailure?1:2);i++) {
            result=0;failure=null;
            Thread worker=new Thread(()->{try{result=Ps4JavaGLProbe.runGL(args[0],args[1]);}catch(Throwable t){failure=t;}});
            worker.start();worker.join(60000);
            if(worker.isAlive()) throw new AssertionError("worker timeout");
            if(expectedFailure) {
                if(failure==null || result!=0) throw new AssertionError("failure not rejected");
                System.out.println("GL_REFERENCE_REJECT "+args[2]+" "+failure.getClass().getName());
            } else if(failure!=null) {failure.printStackTrace(); throw new AssertionError("worker failed");}
            else if(result!=511) throw new AssertionError("partial GL result");
        }
        System.out.println("GL_REFERENCE_PASS "+args[2]+" result="+result);
    }
}
'''

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-opengl-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    inputs={};commands=[]; env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    env['GALLIUM_DRIVER']='softpipe'; env['LIBGL_ALWAYS_SOFTWARE']='true'
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Desktop GL reference failed: '+str(log))
        return p.stdout
    bind(__file__)
    java=read(ROOT/'artifacts/lwjgl-opengl-java-build.json'); native=read(ROOT/'artifacts/lwjgl-opengl-native-build.json')
    core=read(ROOT/'artifacts/lwjgl-java-runner-reference-1.33.json'); original=read(ROOT/'artifacts/lwjgl-native-build.json')
    for report in (java,native):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    core_dll=next(row for row in core['inputs'] if row['path'].endswith('lwjgl.dll') and 'legacy' not in row['path']);bind(core_dll['path'],core_dll['sha256'])
    shutil.copyfile(core_dll['path'],out/'lwjgl.dll');bind(out/'lwjgl.dll')
    command=next(row['command'] for row in original['commands'] if row['name']=='host-compile-common_tools')
    flags=command[1:command.index('-c')]+['-I',str(ROOT/'.deps/lwjgl3-3.3.1/modules/lwjgl/opengl/src/main/c')]
    sources=[Path(next(row['command'][row['command'].index('-c')+1] for row in native['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-o')+1])==Path(obj['path']))) for obj in native['objects']]
    def compile_one(src):
        obj=out/(src.stem+'.o');run([b.LLVM/'clang.exe',*flags,'-c',src,'-o',obj],'compile-'+src.stem);return obj
    with ThreadPoolExecutor(max_workers=6) as pool: objects=list(pool.map(compile_one,sources))
    definition=out/'osmesa.def';definition.write_text('LIBRARY osmesa.dll\nEXPORTS\nOSMesaCreateContextAttribs\nOSMesaMakeCurrent\nOSMesaPixelStore\nOSMesaGetProcAddress\nOSMesaDestroyContext\n');bind(definition)
    import_library=out/'libosmesa.dll.a';run([b.LLVM/'llvm-dlltool.exe','-m','i386:x86-64','-d',definition,'-l',import_library],'mesa-import');bind(import_library)
    bind(ROOT/'.deps/mesa-25.0.7/x64/osmesa.dll')
    bridge=ROOT/'native/lwjgl/opengl/osmesa_bridge.c';bind(bridge);bridge_obj=out/'osmesa_bridge.o'
    run([b.LLVM/'clang.exe',*flags,'-std=gnu11','-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include','-c',bridge,'-o',bridge_obj],'compile-bridge')
    dll=out/'lwjgl_opengl.dll';run([b.LLVM/'clang.exe','-shared','-static',*objects,bridge_obj,import_library,'-o',dll],'link-real-gl');bind(dll)
    fixture=out/'GLReference.java';fixture.write_text(FIXTURE);bind(fixture);classes=out/'classes';classes.mkdir()
    cp=os.pathsep.join((java['coreJar']['path'],java['upstreamOpenGLJar']['path'],java['probeJar']['path']))
    run([b.JDK/'bin/javac.exe','--release','17','-cp',cp,'-d',classes,fixture],'compile-fixture')
    for path in classes.rglob('*.class'):bind(path)
    cases=['success','missing-function','bad-shader','max-version','wrong-origin']
    for name in cases:
        opts=['-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.opengl.explicitInit=true','-Djava.library.path='+str(out)]
        if name in ('missing-function','bad-shader'):opts+=['-Dps4java.gl.failure='+name]
        if name=='max-version':opts+=['-Dorg.lwjgl.opengl.maxVersion=3.1']
        glpath=(out/'wrong-origin.jar').as_posix() if name=='wrong-origin' else Path(java['upstreamOpenGLJar']['path']).as_posix()
        output=run([b.JDK/'bin/java.exe',*opts,'-cp',str(classes)+os.pathsep+cp,'GLReference',Path(java['coreJar']['path']).as_posix(),glpath,name],'execute-'+name)
        if 'GL_REFERENCE_PASS '+name not in output or (name=='success' and 'result=511' not in output):raise ValueError('Missing actual execution result')
    for obj in [*objects,bridge_obj]:bind(obj)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_desktop_java_opengl','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':sorted(commands,key=lambda row:row['log']),
        'casesPassed':len(cases),'expectedResult':511,'actualResult':511,'successfulWorkerContexts':2,'actualJniExecuted':True,
        'upstreamOpenGLJavaClassesUnchanged':True,'upstreamOpenGLJniExecuted':True,'actualMesaContextAndPixels':True,
        'threadLocalJniTableInstalled':True,'shaderTextureDepthFramebufferAndBlitVerified':True,
        'consoleTested':False,'javaOpenGLVerified':False,'nativePlay':False,
        'scope':'Windows Java 17 with real LWJGL 3.3.1 JNI and Mesa 25.0.7 softpipe. No Orbis JVM execution or game performance claim.'}
    data=json.dumps(result,indent=2)+'\n';(out/'reference-report.json').write_text(data)
    target=ROOT/'artifacts/lwjgl-opengl-desktop-reference.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'cases':len(cases),'result':511,'report':str(target)}))

if __name__=='__main__':main()
