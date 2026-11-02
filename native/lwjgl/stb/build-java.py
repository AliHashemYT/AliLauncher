"""Source-build the complete pinned STB API and the narrowly extended Orbis loader."""
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
SOURCE=ROOT/'.deps/lwjgl3-3.3.1';PIN='ad602750ad87939276d1889b28a757061e90715b'

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-stb-java')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting STB Java binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('STB Java build failed '+str(log))
    bind(__file__);here=Path(__file__).parent
    java=read(ROOT/'artifacts/glfw-java-port-build.json');gl=read(ROOT/'artifacts/lwjgl-opengl-java-build.json')
    image=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    tree=subprocess.run(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],check=True,capture_output=True,text=True).stdout
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    def upstream(path):
        relative=path.relative_to(SOURCE).as_posix();raw=path.read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=blobs.get(relative):raise ValueError('Unpinned STB Java source '+relative)
        return bind(path)
    library_source=Path(gl['outputDirectory'])/'Library.java';bind(library_source)
    core=java['coreJar'];bind(core['path'],core['sha256'])
    text=library_source.read_text();old='if (!"lwjgl".equals(name) && !"lwjgl_opengl".equals(name))'
    if text.count(old)!=1:raise ValueError('Unexpected Orbis library loader anchor')
    derivative=out/'Library.java';derivative.write_text(text.replace(old,'if (!"lwjgl".equals(name) && !"lwjgl_opengl".equals(name) && !"lwjgl_stb".equals(name))'));bind(derivative)
    sources=sorted((SOURCE/'modules/lwjgl/stb/src/generated/java').rglob('*.java'))
    for source in sources:upstream(source)
    upstream(SOURCE/'LICENSE.md')
    libstb=next(source for source in sources if source.name=='LibSTB.java');text=libstb.read_text()
    old='String libName = Platform.mapLibraryNameBundled("lwjgl_stb");'
    if text.count(old)!=1:raise ValueError('Unexpected STB bundled naming anchor')
    fixed=out/'LibSTB.java';fixed.write_text(text.replace(old,'String libName = Platform.get() == Platform.ORBIS ? "lwjgl_stb" : Platform.mapLibraryNameBundled("lwjgl_stb");'));bind(fixed)
    annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation)
    options=['--system','none','--module-path',os.pathsep.join((str(Path(image['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline']
    core_classes=out/'core-classes';core_classes.mkdir()
    run([b.JDK/'bin/javac.exe',*options,'-cp',os.pathsep.join((core['path'],str(annotation))),'-d',core_classes,derivative],'compile-core-loader')
    changed={p.relative_to(core_classes).as_posix():p.read_bytes() for p in core_classes.rglob('*.class')}
    if set(changed)!={'org/lwjgl/system/Library.class'}:raise ValueError('Unexpected core derivative classes')
    def jar(path,entries):
        with zipfile.ZipFile(path,'w') as target:
            for name in sorted(entries):
                entry=zipfile.ZipInfo(name,(2026,7,21,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;target.writestr(entry,entries[name])
        return {**bind(path),'bytes':path.stat().st_size}
    with zipfile.ZipFile(core['path']) as oldjar:entries={item.filename:oldjar.read(item.filename) for item in oldjar.infolist() if not item.is_dir()}
    original=dict(entries);entries.update(changed)
    core_jar=jar(out/'lwjgl-orbis-core-stb-3.3.1.jar',entries)
    if any(entries[name]!=data for name,data in original.items() if name!='org/lwjgl/system/Library.class'):raise ValueError('Core entries changed outside loader')
    classes=out/'stb-classes';classes.mkdir()
    run([b.JDK/'bin/javac.exe',*options,'-cp',os.pathsep.join((core_jar['path'],str(annotation))),'-d',classes,*[fixed if source==libstb else source for source in sources]],'compile-full-stb-api')
    entries={p.relative_to(classes).as_posix():p.read_bytes() for p in classes.rglob('*.class')}
    if not entries or any(raw[:8]!=b'\xca\xfe\xba\xbe\x00\x00\x00\x3d' for raw in entries.values()):raise ValueError('STB class version mismatch')
    entries['META-INF/LICENSE-LWJGL.txt']=(SOURCE/'LICENSE.md').read_bytes()
    notices=[]
    for header in sorted((SOURCE/'modules/lwjgl/stb/src/main/c').glob('*')):
        if not header.is_file():continue
        upstream(header);text=header.read_text(encoding='utf-8');marker=text.rfind('ALTERNATIVE A - MIT License')
        if marker<0:raise ValueError('STB license block unavailable '+header.name)
        start=text.rfind('/*',0,marker);license_text=text[start:]
        filename='LICENSE-'+header.name+'.txt';notice=out/filename;notice.write_text(license_text);bind(notice);notices.append(b.binding(notice))
        entries['META-INF/'+filename]=license_text.encode()
    stb_jar=jar(out/'lwjgl-orbis-stb-3.3.1.jar',entries)
    for path in [*core_classes.rglob('*.class'),*classes.rglob('*.class')]:bind(path)
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_full_java_stb_orbis_loader','sourceVersion':'3.3.1','sourceCommit':PIN,'outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'coreJar':core_jar,'baselineCoreJar':core,'changedCoreEntries':['org/lwjgl/system/Library.class'],
        'baselineCoreEntriesPreserved':True,'stbJar':stb_jar,'generatedJavaSourceCount':len(sources),'generatedJavaClassCount':len(list(classes.rglob('*.class'))),
        'changedStbSources':['org/lwjgl/stb/LibSTB.java'],'libStbOrbisRawName':'lwjgl_stb','licenses':notices,'nativeModuleName':'lwjgl_stb',
        'consoleTested':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/stb-java-build.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'sources':len(sources),'jarBytes':stb_jar['bytes'],'report':str(target)}))
if __name__=='__main__':main()
