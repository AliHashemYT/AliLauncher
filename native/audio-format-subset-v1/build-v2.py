"""Build the two unchanged source AudioFormat types as a separate desktop subset.

This is not integrated into GPU1.40 and does not alter any existing image/report.
Host compiler symbols supply AudioSystem.NOT_SPECIFIED only; all emitted class
references must close over the actual target base plus four subset classes.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-audio-format-subset-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-audio-format-subset-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def pinned(p):
        relative=Path(p).relative_to(SOURCE).as_posix()
        expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse',PIN+':'+relative],text=True).strip()
        raw=Path(p).read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected
        return bind(p)
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(command,name):
        command=list(map(str,command));bind(command[0])
        p=subprocess.run(command,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        return p.stdout+p.stderr
    bind(__file__);baseline_path=ROOT/'artifacts/java-xml-image-v1.json';bind(baseline_path)
    baseline=json.loads(baseline_path.read_text());assert baseline['sourceCommit']==PIN
    previous=baseline['beansSubsetJmod'];bind(previous['path'],previous)
    source=SOURCE/'src/java.desktop/share/classes/javax/sound/sampled/AudioFormat.java'
    constant_source=source.with_name('AudioSystem.java');pinned(source);pinned(constant_source)
    assert re.search(r'public static final int NOT_SPECIFIED\s*=\s*-1\s*;',constant_source.read_text())
    for module in ('java.base','java.desktop'):bind(JDK/'jmods'/(module+'.jmod'))
    constant=run([JDK/'bin/javap.exe','-constants','javax.sound.sampled.AudioSystem'],'compiler-constant-contract')
    assert 'public static final int NOT_SPECIFIED = -1;' in constant
    # Only this copied unchanged source is a patch-module source root; javac
    # cannot implicitly compile other upstream desktop implementation files.
    selected=out/'source';selected.mkdir();copied=selected/'AudioFormat.java';shutil.copyfile(source,copied);bind(copied)
    classes=out/'classes';headers=out/'headers'
    run([JDK/'bin/javac.exe','--system',JDK,'--patch-module','java.desktop='+str(selected),'-implicit:none','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-h',headers,'-d',classes,copied],'compile-pinned-audio-format')
    added={'javax/sound/sampled/AudioFormat.class','javax/sound/sampled/AudioFormat$Encoding.class'}
    assert {p.relative_to(classes).as_posix() for p in classes.rglob('*.class')}==added
    assert not list(headers.rglob('*.h'))
    jmods=out/'jmods';jmods.mkdir();available=set();preserved=[]
    for module in baseline['bootstrapModules']:
        p=Path(baseline['outputDirectory'])/'jmods'/(module+'.jmod');bind(p);shutil.copyfile(p,jmods/p.name)
        with zipfile.ZipFile(p) as z:
            available.update(n[8:-6] for n in z.namelist() if n.startswith('classes/') and n.endswith('.class'))
    with zipfile.ZipFile(previous['path']) as z:
        for name in z.namelist():
            if name.startswith('classes/') and name.endswith('.class') and name!='classes/module-info.class':
                p=classes/name[8:];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name));preserved.append(bind(p))
    descriptor=out/'module-info.java';descriptor.write_text('module java.desktop { exports java.beans; exports javax.sound.sampled; }\n');bind(descriptor)
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--patch-module','java.desktop='+str(classes),'-source','17','-target','17','-d',classes,descriptor],'compile-target-subset-descriptor')
    expected=added|{'module-info.class','java/beans/PropertyChangeEvent.class','java/beans/PropertyChangeListener.class'}
    assert {p.relative_to(classes).as_posix() for p in classes.rglob('*.class')}==expected
    parser=ROOT/'native/minecraft-entry-audit-v1/audit.py';bind(parser)
    spec=importlib.util.spec_from_file_location('audio_format_reference_parser',parser);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    closure=[];available.update(n[:-6] for n in expected)
    for relative in sorted(added):
        name,refs,methods=module.pool((classes/relative).read_bytes())
        # javac retains an unused Class constant for the inlined -1 constant.
        # A CP-only inventory is deliberately conservative; separately inspect
        # the actual emitted instructions before exempting that exact entry.
        unknown=refs-available
        assert unknown <= {'javax/sound/sampled/AudioSystem'},sorted(unknown)
        disassembly=run([JDK/'bin/javap.exe','-p','-c','-s',classes/relative],
            'actual-instructions-'+Path(relative).stem.replace('$','-'))
        assert 'javax/sound/sampled/AudioSystem' not in disassembly
        assert all(m['owner']!='javax/sound/sampled/AudioSystem' for m in methods)
        closure.append(dict(className=name,constantPoolReferences=sorted(refs),
            unusedConstantPoolClassNames=sorted(unknown),
            instructionListing=commands[-1]['log'],audioSystemRuntimeReferenceFound=False))
    legal=out/'legal';legal.mkdir()
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):pinned(SOURCE/name);shutil.copyfile(SOURCE/name,legal/name);bind(legal/name)
    desktop=out/'java.desktop.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',desktop],'create-source-subset-jmod')
    shutil.copyfile(desktop,jmods/'java.desktop.jmod')
    fixture=HERE/'AudioFormatRuntimeProbe.java';bind(fixture);fixtureclasses=out/'fixture'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.desktop','-source','17','-target','17','-d',fixtureclasses,fixture],'compile-against-target-jmods')
    jar=out/'ps4-audio-format-runtime-probe.jar'
    run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',fixtureclasses,'.'],'package-fixture')
    passed=run([JDK/'bin/java.exe','-Xms32m','-Xmx32m','--limit-modules','java.base,java.desktop','--add-modules','java.desktop','--patch-module','java.desktop='+str(classes),'-cp',jar,'AudioFormatRuntimeProbe'],'actual-source-host-reference')
    assert 'AUDIO_FORMAT_RESULT 32' in passed
    for row in list(inputs.values()):assert binding(row['path'])==row
    result=dict(schema=1,status='compiled_source_audio_format_subset_and_passed_host_reference',sourceCommit=PIN,
        outputDirectory=str(out),baselineImageBuild=bind(baseline_path),previousDesktopJmod=previous,
        desktopJmod=bind(desktop),moduleDescriptor=bind(descriptor),classFiles=[bind(p) for p in sorted(classes.rglob('*.class'))],
        unchangedBeans=preserved,addedClassNames=sorted(added),addedNativeBindings=0,generatedNativeHeaders=0,
        source=bind(source),constantSource=bind(constant_source),constantCompilerCatalog='Host Java17 AudioSystem.NOT_SPECIFIED=-1, independently matched to the pinned source; only a compile-time inlined constant.',
        targetClassReferenceClosure=closure,probeJar=bind(jar),fixtureChecks=32,actualSourceHostVmExecuted=True,
        targetCompileCatalogUsedForFixture=True,hostClassesCopied=False,targetRuntimeImageBuilt=False,integratedIntoGpu140=False,
        fullJavaDesktopImplemented=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,
        scope='Separate source-built four-type desktop subset (two preserved bean types plus AudioFormat/Encoding), module descriptor and32-check source-patched host reference. Not a new runtime image, PS4 result, sampled-audio device backend, Ogg decoding, Minecraft startup or full desktop implementation.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],report=str(target),checks=32,desktopJmod=result['desktopJmod'])))

if __name__=='__main__':main()
