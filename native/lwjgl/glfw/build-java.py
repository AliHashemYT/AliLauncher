"""Keep the original GLFW API; replace only its Orbis library-provider route."""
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
PIN='ad602750ad87939276d1889b28a757061e90715b'
def main():
    out=Path('D:/PS4-Java-Builds/glfw-java-port')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);env=dict(os.environ)
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GLFW Java port failed: '+str(log))
    bind(__file__);native=read(ROOT/'artifacts/glfw34-native-build.json');gl=read(ROOT/'artifacts/lwjgl-opengl-java-build.json');base=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    jar=Path(native['javaJar']['path']);bind(jar,native['javaJar']['sha256'])
    source_root=ROOT/'.deps/lwjgl3-3.3.1';source=source_root/'modules/lwjgl/glfw/src/generated/java/org/lwjgl/glfw/GLFW.java';bind(source)
    raw=subprocess.run(['git','-c','safe.directory='+str(source_root),'-C',str(source_root),'show',PIN+':modules/lwjgl/glfw/src/generated/java/org/lwjgl/glfw/GLFW.java'],check=True,capture_output=True).stdout
    if source.read_bytes().replace(b'\r\n',b'\n')!=raw.replace(b'\r\n',b'\n'):raise ValueError('GLFW source is not pinned')
    text=raw.decode();old='private static final SharedLibrary GLFW = Library.loadNative('
    if text.count(old)!=1:raise ValueError('Unexpected library initialization')
    text=text.replace(old,'private static final SharedLibrary GLFW = Platform.get() == Platform.ORBIS ? OrbisGlfwLibrary.open() : Library.loadNative(')
    derivative=out/'GLFW.java';derivative.write_text(text);bind(derivative)
    provider=ROOT/'native/lwjgl/glfw/java/org/lwjgl/glfw/OrbisGlfwLibrary.java';probe=ROOT/'native/lwjgl/glfw/java/org/lwjgl/glfw/Ps4JavaGlfwProbe.java'
    for path in (provider,probe):bind(path)
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation)
    for key in ('coreJar','upstreamOpenGLJar'):bind(gl[key]['path'],gl[key]['sha256'])
    classes=out/'classes';classes.mkdir();cp=os.pathsep.join((gl['coreJar']['path'],gl['upstreamOpenGLJar']['path'],str(jar),str(annotation)))
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(base['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',cp,'-d',classes,derivative,provider,probe],'compile-java')
    changed={path.relative_to(classes).as_posix():path.read_bytes() for path in classes.rglob('*.class')}
    with zipfile.ZipFile(jar) as upstream:entries={i.filename:upstream.read(i.filename) for i in upstream.infolist() if not i.is_dir()}
    entries.update(changed);packaged=out/'lwjgl-orbis-glfw-3.3.1.jar'
    with zipfile.ZipFile(packaged,'w') as target:
        for name in sorted(entries):
            info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,entries[name])
    for path in classes.rglob('*.class'):bind(path)
    result={'schema':1,'status':'compiled_java_glfw_orbis_provider','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'jar':{**bind(packaged),'bytes':packaged.stat().st_size},'changedEntries':sorted(changed),'upstreamJar':native['javaJar'],'coreJar':gl['coreJar'],'glJar':gl['upstreamOpenGLJar'],
        'expectedResult':511,'actualOrbisPlatform':True,'nativeModuleName':'lwjgl_glfw','consoleTested':False,'javaGlfwVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-port-build.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'report':str(target)}))
if __name__=='__main__':main()
