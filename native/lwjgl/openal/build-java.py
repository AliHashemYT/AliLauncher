"""Derive only the Orbis ALC provider route; preserve the official AL API bytes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
PIN='ad602750ad87939276d1889b28a757061e90715b'
def bind(path,sha=None):
    p=Path(path).resolve();digest=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha is not None and digest!=sha:raise ValueError('Changed bound input '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':digest}
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-openal-java')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[];commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def add(path,sha=None):row=bind(path,sha);inputs.append(row);return row
    def read(path):add(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        command=list(map(str,command));add(command[0]);p=subprocess.run(command,capture_output=True,text=True,env=env,timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
    add(__file__);stb=read(ROOT/'artifacts/stb-java-build.json');base=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json');core=add(stb['coreJar']['path'],stb['coreJar']['sha256'])
    sourceRoot=ROOT/'.deps/lwjgl3-3.3.1';source=sourceRoot/'modules/lwjgl/openal/src/main/java/org/lwjgl/openal/ALC.java';add(source)
    raw=subprocess.run(['git','-c','safe.directory='+str(sourceRoot),'-C',str(sourceRoot),'show',PIN+':modules/lwjgl/openal/src/main/java/org/lwjgl/openal/ALC.java'],check=True,capture_output=True).stdout
    if source.read_bytes().replace(b'\r\n',b'\n')!=raw.replace(b'\r\n',b'\n'):raise ValueError('ALC source differs from pinned revision')
    text=raw.decode();edits=[('    public static void create() {','    public static void create() {\n        if (Platform.get() == Platform.ORBIS) { create(OrbisOpenALLibrary.open()); return; }'),('    public static void create(String libName) {','    public static void create(String libName) {\n        if (Platform.get() == Platform.ORBIS) {\n            if (!"openal".equals(libName) && !"lwjgl_openal".equals(libName)) throw new UnsatisfiedLinkError("Unavailable Orbis OpenAL library: " + libName);\n            create(OrbisOpenALLibrary.open()); return;\n        }')]
    for old,new in edits:
        if text.count(old)!=1:raise ValueError('ALC source anchor differs')
        text=text.replace(old,new)
    derivative=out/'ALC.java';derivative.write_text(text);add(derivative)
    matches=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl/lwjgl-openal/3.3.1').glob('*/*3.3.1.jar'));assert len(matches)==1
    upstream=matches[0];assert hashlib.sha1(upstream.read_bytes()).hexdigest()==upstream.parent.name;add(upstream)
    annotations=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';add(annotations)
    providers=sorted((HERE/'java').rglob('*.java'))
    for p in providers:add(p)
    classes=out/'classes';classes.mkdir();jdk=ROOT/'.deps/jdk-17.0.16+8'
    run([jdk/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(base['directory'])/'classes'),unsupported['sourceClassDirectory'])),'--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-cp',os.pathsep.join((core['path'],str(upstream),str(annotations))),'-d',classes,derivative,*providers],'compile-java')
    changed={p.relative_to(classes).as_posix():p.read_bytes() for p in classes.rglob('*.class')}
    assert changed and all(x.startswith('org/lwjgl/openal/ALC') or x in ['org/lwjgl/openal/OrbisOpenALLibrary.class','org/lwjgl/openal/Ps4JavaOpenALProbe.class'] for x in changed)
    assert all(data[:8]==b'\xca\xfe\xba\xbe\x00\x00\x00\x3d' for data in changed.values())
    with zipfile.ZipFile(upstream) as old:entries={i.filename:old.read(i.filename) for i in old.infolist() if not i.is_dir()}
    original=dict(entries);entries.update(changed);packaged=out/'lwjgl-orbis-openal-3.3.1.jar'
    with zipfile.ZipFile(packaged,'w') as jar:
        for name in sorted(entries):info=zipfile.ZipInfo(name,(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;jar.writestr(info,entries[name])
    assert all(entries[name]==data for name,data in original.items() if name not in changed)
    for row in inputs:assert bind(row['path'])==row
    report={'schema':1,'status':'compiled_java_orbis_openal_provider_and_probe','outputDirectory':str(out),'inputs':inputs,'commands':commands,'jar':bind(packaged),'coreJar':core,'officialOpenALJar':bind(upstream),'changedEntries':sorted(changed),'unmodifiedClassesPreserved':True,'actualOrbisPlatform':True,'builtinModuleName':'lwjgl_openal','expectedBuiltinBindings':['JNI_OnLoad_lwjgl_openal','Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle','Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup'],'jniMinimum':'1.8','upstreamOpenALUsesExistingGenericCoreJni':True,'consoleTested':False,'javaOpenALVerified':False,'audibleToneConfirmed':False,'nativePlay':False}
    target=ROOT/'artifacts/openal-lwjgl-java-build.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps({'status':report['status'],'report':str(target)}))
if __name__=='__main__':main()
