"""Link two identical target images; audit the exact audio-format-only delta."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-audio-format-image-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-audio-format-image-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('java-xml-image-v1.json');subset=read('java-audio-format-subset-v2.json')
    assert subset['baselineImageBuild']==bind(ROOT/'artifacts/java-xml-image-v1.json') and subset['addedNativeBindings']==0 and subset['fixtureChecks']==32
    for data in (old,subset):
        for row in data['inputs']:bind(row['path'],row)
    bind(old['runtimeImage']['path'],old['runtimeImage']);bind(subset['desktopJmod']['path'],subset['desktopJmod'])
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,name,negative=False):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedFailure=negative,log=bind(log)))
        assert (p.returncode!=0) if negative else p.returncode==0,str(log)
        return p.stdout+p.stderr
    jmods=out/'jmods';jmods.mkdir()
    for name in old['bootstrapModules']:
        source=Path(subset['desktopJmod']['path']) if name=='java.desktop' else Path(old['outputDirectory'])/'jmods'/(name+'.jmod')
        bind(source);shutil.copyfile(source,jmods/(name+'.jmod'));bind(jmods/(name+'.jmod'))
    for suffix in ('a','b'):
        run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(old['bootstrapModules']),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=bind(out/'image-a/lib/modules');assert bind(out/'image-b/lib/modules')['sha256']==image['sha256']
    audit=HERE/'ImageAudit.java';bind(audit);tools=out/'tools';exports=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED']
    run([JDK/'bin/javac.exe',*exports,'-d',tools,audit],'compile-auditor')
    classes=Path(subset['outputDirectory'])/'classes'
    command=[JDK/'bin/java.exe',*exports,'-cp',tools,'ImageAudit',out/'image-a/lib/modules',old['runtimeImage']['path'],classes,subset['desktopJmod']['path']]
    audits=[]
    for suffix in ('a','b'):
        c=list(command);c[6]=out/('image-'+suffix)/'lib/modules';audits.append(json.loads(run(c,'audit-'+suffix)))
    assert audits[0]==audits[1]
    oldcopy=out/'old-image-negative-copy';shutil.copyfile(old['runtimeImage']['path'],oldcopy);assert bind(oldcopy)['sha256']==old['runtimeImage']['sha256']
    missing=list(command);missing[6]=oldcopy;text=run(missing,'reject-old-image',True);assert 'resource set' in text
    mutated=out/'mutant-classes';shutil.copytree(classes,mutated)
    p=mutated/'javax/sound/sampled/AudioFormat.class';data=bytearray(p.read_bytes());data[-1]^=1;p.write_bytes(data);bind(p)
    wrong=list(command);wrong[8]=mutated;text=run(wrong,'reject-class-byte-mismatch',True);assert 'new class' in text
    bind(subset['probeJar']['path'],subset['probeJar'])
    passed=run([JDK/'bin/java.exe','-Xms32m','-Xmx32m','--limit-modules','java.base,java.desktop','--add-modules','java.desktop','--patch-module','java.desktop='+str(classes),'-cp',subset['probeJar']['path'],'AudioFormatRuntimeProbe'],'preserved-source-host-fixture')
    assert 'AUDIO_FORMAT_RESULT 32' in passed
    result=dict(schema=1,status='built_audio_format_image_with_exact_preserved_resource_audit',sourceCommit=old['sourceCommit'],outputDirectory=str(out),
        previousBuild=bind(ROOT/'artifacts/java-xml-image-v1.json'),previousRuntimeImage=old['runtimeImage'],subsetBuild=bind(ROOT/'artifacts/java-audio-format-subset-v2.json'),
        runtimeImage=image,bootstrapModules=old['bootstrapModules'],platformModules=old['platformModules'],
        moduleArchives={p.stem:bind(p) for p in sorted(jmods.glob('*.jmod'))},desktopClasses=subset['classFiles'],
        imageAudit=audits[0],independentlyLinkedImagesIdentical=True,negativeImageCases=2,loaderMapChanged=False,
        hostClassesCopied=False,newNativeBindings=0,fullJavaDesktopImplemented=False,probeJar=subset['probeJar'],probeChecks=32,
        inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,
        scope='Same six source-built modules. Exactly AudioFormat/Encoding added; existing resources preserved except desktop descriptor and two jlink metadata classes. Source-patched host fixture only; no target image execution, game decoding or full desktop claim.')
    for row in list(inputs.values()):assert binding(row['path'])==row
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),image=image,audit=audits[0])))

if __name__=='__main__':main()
