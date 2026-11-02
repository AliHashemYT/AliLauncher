"""Private deterministic LWJGL 3.3.1 Java derivative with an explicit Orbis core route."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected Java source anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-java-port')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def run(command,name):
        command=list(map(str,command));env=os.environ.copy()
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        p=subprocess.run(command,capture_output=True,text=True,env=env,timeout=120)
        (out/(name+'.log')).write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode})
        if p.returncode:raise ValueError('Java port build failed '+str(out/(name+'.log')))
    bind(__file__)
    audit_path=ROOT/'artifacts/lwjgl-java-integration-audit.json';audit=json.loads(audit_path.read_text());bind(audit_path)
    for row in audit['inputs']:bind(row['path'],row['sha256'])
    cache=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1'
    jar=cache/'org.lwjgl/lwjgl/3.3.1/ae58664f88e18a9bb2c77b063833ca7aaec484cb/lwjgl-3.3.1.jar'
    annotation=cache/'com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar'
    for path,sha in ((jar,'ae58664f88e18a9bb2c77b063833ca7aaec484cb'),(annotation,'25ea2e8b0c338a877313bd4672d3fe056ea78f0d')):
        if hashlib.sha1(path.read_bytes()).hexdigest()!=sha:raise ValueError('Upstream JAR identity mismatch')
        bind(path)
    source=ROOT/'.deps/lwjgl3-3.3.1/modules/lwjgl/core/src/main/java/org/lwjgl/system'
    platform=(source/'Platform.java').read_text();library=(source/'Library.java').read_text()
    platform=replace_once(platform,'    LINUX("Linux", "linux") {','''    ORBIS("Orbis", "orbis") {
        @Override String mapLibraryName(String name) {
            // JVM built-in lookup uses its pinned BSD lib*.so naming convention.
            return System.mapLibraryName(name);
        }
    },
    LINUX("Linux", "linux") {''')
    platform=replace_once(platform,'        if (osName.startsWith("Windows")) {',
        '        if (osName.equals("Orbis")) {\n            current = ORBIS;\n        } else if (osName.startsWith("Windows")) {')
    anchor='        apiLog("Loading JNI library: " + name);'
    library=replace_once(library,anchor,'''        if (Platform.get() == Platform.ORBIS) {
            // This first port exposes the genuine statically linked core only.
            if (!"lwjgl".equals(name)) throw new UnsatisfiedLinkError("Orbis JNI module is not available: " + name);
            loadLibrary.accept(name);
            return;
        }
'''+anchor)
    classes=out/'classes';classes.mkdir();sources=[]
    for name,text in (('Platform.java',platform),('Library.java',library)):
        path=out/name;path.write_text(text);sources.append(path);bind(path)
    probe=ROOT/'native/lwjgl/java/org/lwjgl/system/Ps4LwjglJavaProbe.java';bind(probe)
    image_path=ROOT/'artifacts/openjdk-runtime-image.json';image=json.loads(image_path.read_text());bind(image_path)
    unsupported_path=ROOT/'artifacts/openjdk-unsupported-image.json';unsupported=json.loads(unsupported_path.read_text());bind(unsupported_path)
    for row in unsupported['inputs']:bind(row['path'],row['sha256'])
    javac=b.JDK/'bin/javac.exe';bind(javac)
    run([javac,'--system','none','--module-path',os.pathsep.join(map(str,(Path(image['directory'])/'classes',unsupported['sourceClassDirectory']))),'--add-modules','java.base,jdk.unsupported',
        '-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-cp',os.pathsep.join(map(str,(jar,annotation))),
        '-d',classes,*sources,probe],'compile-java-port')
    changed={path.relative_to(classes).as_posix():path.read_bytes() for path in classes.rglob('*.class')}
    if 'org/lwjgl/system/Ps4LwjglJavaProbe.class' not in changed:raise ValueError('Probe bytecode missing')
    if any(raw[:8]!=b'\xca\xfe\xba\xbe\x00\x00\x00\x3d' for raw in changed.values()):raise ValueError('Wrong derivative class version')
    packaged=out/'lwjgl-orbis-core-3.3.1.jar';entries={}
    with zipfile.ZipFile(jar) as old:
        for info in old.infolist():
            if not info.is_dir():entries[info.filename]=old.read(info.filename)
    entries.update(changed)
    # Preserve the upstream license resource and every unchanged upstream class byte.
    with zipfile.ZipFile(packaged,'w') as target:
        for name in sorted(entries):
            info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,entries[name])
    probe_file=classes/'org/lwjgl/system/Ps4LwjglJavaProbe.class';bind(probe_file);bind(packaged)
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_java_orbis_core_port','sourceVersion':'3.3.1','sourceCommit':audit['sourceCommit'],
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'upstreamJar':bind(jar),
        'jar':{**bind(packaged),'bytes':packaged.stat().st_size},'probeClass':{**bind(probe_file),'bytes':probe_file.stat().st_size},
        'changedEntries':sorted(changed),'requiredAllocatorOption':'-Dorg.lwjgl.system.allocator=system','expectedResult':255,
        'actualOrbisPlatform':True,'coreBuiltinLibraryName':'lwjgl','glfwAvailable':False,'openalAvailable':False,
        'consoleTested':False,'javaLwjglCoreVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    target=ROOT/'artifacts/lwjgl-java-port-build.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'jarBytes':packaged.stat().st_size,'report':str(target)}))
if __name__=='__main__':main()
