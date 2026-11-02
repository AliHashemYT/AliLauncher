"""Preserve verified jars and compile the Java/Mesa bridge against pinned APIs."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec); spec.loader.exec_module(b)

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-opengl-java')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    inputs={}; commands=[]
    def bind(path,sha=None): row=b.binding(path,sha); inputs[row['path']]=row; return row
    def read(path): bind(path); return json.loads(Path(path).read_text())
    def run(command,name):
        cmd=list(map(str,command)); bind(cmd[0]); env=dict(os.environ)
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120)
        log=out/(name+'.log'); log.write_text(p.stdout+p.stderr); commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('GL Java build failed: '+str(log))
    bind(__file__)
    core=read(ROOT/'artifacts/lwjgl-java-port-build.json'); unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json'); image=read(ROOT/'artifacts/openjdk-runtime-image.json')
    bind(core['jar']['path'],core['jar']['sha256'])
    source=Path(core['outputDirectory'])/'Library.java'; bind(source)
    text=source.read_text(); old='if (!"lwjgl".equals(name))'
    if text.count(old)!=1: raise ValueError('Unexpected verified core loading rule')
    library=out/'Library.java'; library.write_text(text.replace(old,'if (!"lwjgl".equals(name) && !"lwjgl_opengl".equals(name))')); bind(library)
    matches=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl/lwjgl-opengl/3.3.1').glob('*/*3.3.1.jar'))
    if len(matches)!=1: raise ValueError('Expected one official OpenGL jar')
    gljar=matches[0]
    if hashlib.sha1(gljar.read_bytes()).hexdigest()!=gljar.parent.name: raise ValueError('OpenGL Maven identity mismatch')
    bind(gljar)
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar'; bind(annotation)
    probe=ROOT/'native/lwjgl/opengl/java/org/lwjgl/opengl/Ps4JavaGLProbe.java'; bind(probe)
    classes=out/'classes'; classes.mkdir()
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join(map(str,(Path(image['directory'])/'classes',unsupported['sourceClassDirectory']))),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline',
        '-cp',os.pathsep.join(map(str,(core['jar']['path'],gljar,annotation))),'-d',classes,library,probe],'compile-java')
    changed={path.relative_to(classes).as_posix():path.read_bytes() for path in classes.rglob('*.class')}
    if set(changed)!={'org/lwjgl/system/Library.class','org/lwjgl/opengl/Ps4JavaGLProbe.class'}: raise ValueError('Unexpected derivative entries')
    def jar(path,entries):
        with zipfile.ZipFile(path,'w') as target:
            for name in sorted(entries):
                info=zipfile.ZipInfo(name,(2026,7,21,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; target.writestr(info,entries[name])
        return {**bind(path),'bytes':path.stat().st_size}
    with zipfile.ZipFile(core['jar']['path']) as original: entries={i.filename:original.read(i.filename) for i in original.infolist() if not i.is_dir()}
    entries['org/lwjgl/system/Library.class']=changed['org/lwjgl/system/Library.class']
    derivative=jar(out/'lwjgl-orbis-core-gl-3.3.1.jar',entries)
    probejar=jar(out/'ps4-java-opengl-probe.jar',{'org/lwjgl/opengl/Ps4JavaGLProbe.class':changed['org/lwjgl/opengl/Ps4JavaGLProbe.class']})
    for path in classes.rglob('*.class'): bind(path)
    for row in list(inputs.values()): bind(row['path'],row['sha256'])
    result={'schema':1,'status':'compiled_java_opengl_probe','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'coreJar':derivative,'upstreamOpenGLJar':{**bind(gljar),'bytes':gljar.stat().st_size},'probeJar':probejar,
        'changedCoreEntries':['org/lwjgl/system/Library.class'],'upstreamOpenGLClassesUnchanged':True,
        'expectedResult':511,'requiredOptions':['-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.opengl.explicitInit=true'],
        'consoleTested':False,'javaOpenGLVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n'; (out/'build-report.json').write_text(data)
    report=ROOT/'artifacts/lwjgl-opengl-java-build.json'; report.write_text(data)
    print(json.dumps({'status':result['status'],'report':str(report)}))

if __name__=='__main__': main()
