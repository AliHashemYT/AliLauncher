"""Extend the proven source image with actual OpenJDK text attributes/shaping."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, importlib.util, json, os, shutil, subprocess, zipfile
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8'; SOURCE=ROOT/'.deps/openjdk17-bsd'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-minecraft-text-image-v2.json'; assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-minecraft-text-image-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    env=dict(os.environ)
    for name in ("_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"):env.pop(name,None)
    def bind(p,row=None):
        b=binding(p)
        if row: assert b==row,str(p)
        assert b['path'] not in inputs or inputs[b['path']]==b
        inputs[b['path']]=b;return b
    def run(c,name,negative=False):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert (p.returncode!=0) if negative else (p.returncode==0),str(log)
        return p.stdout+p.stderr
    bind(__file__);basepath=ROOT/'artifacts/java-ec-image-v1.json';bind(basepath);old=json.loads(basepath.read_text());assert old['sourceCommit']==PIN
    jmods=out/'jmods';jmods.mkdir();classes=out/'classes';selected=out/'source';selected.mkdir();sourcefiles=[]
    for name,row in old['moduleArchives'].items():bind(row['path'],row);shutil.copyfile(row['path'],jmods/(name+'.jmod'))
    for name in ('TextAttribute.java','NumericShaper.java','JavaAWTFontAccessImpl.java'):
        p=SOURCE/'src/java.desktop/share/classes/java/awt/font'/name
        relative=p.relative_to(SOURCE).as_posix();expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse',PIN+':'+relative],text=True).strip()
        data=p.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected
        bind(p);copy=selected/name;shutil.copyfile(p,copy);bind(copy);sourcefiles.append(copy)
    headers=out/'headers'
    run([JDK/'bin/javac.exe','--system',JDK,'--patch-module','java.desktop='+str(selected),'-implicit:none','-XDstringConcat=inline','-h',headers,'-d',classes,*sourcefiles],'compile-unchanged-openjdk-types')
    assert not list(headers.rglob('*.h'))
    added={p.relative_to(classes).as_posix() for p in classes.rglob('*.class')}
    assert added and all(n.startswith('java/awt/font/') for n in added)
    with zipfile.ZipFile(jmods/'java.desktop.jmod') as z:
        for name in z.namelist():
            if name.startswith('classes/') and name.endswith('.class') and name!='classes/module-info.class':
                p=classes/name[8:];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name));bind(p)
    descriptor=out/'module-info.java';descriptor.write_text('module java.desktop { exports java.beans; exports javax.sound.sampled; exports java.awt.font; }\n');bind(descriptor)
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--patch-module','java.desktop='+str(classes),'-d',classes,descriptor],'compile-actual-target-descriptor')
    available=set()
    for p in jmods.glob('*.jmod'):
        with zipfile.ZipFile(p) as z:available.update(n[8:-6] for n in z.namelist() if n.startswith('classes/') and n.endswith('.class'))
    available.update(n[:-6] for n in added)
    parser=ROOT/'native/minecraft-entry-audit-v1/audit.py';bind(parser);spec=importlib.util.spec_from_file_location('text_closure',parser);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    closure=[]
    for relative in sorted(added):
        name,refs,methods=module.pool((classes/relative).read_bytes());missing=refs-available
        assert not missing,(relative,sorted(missing))
        closure.append(dict(className=name,references=sorted(refs)))
    legal=out/'legal';legal.mkdir()
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):p=SOURCE/name;bind(p);shutil.copyfile(p,legal/name)
    desktop=out/'java.desktop.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',desktop],'create-target-desktop-module')
    shutil.copyfile(desktop,jmods/'java.desktop.jmod')
    fixture=HERE/'TextRuntimeProbe.java';bind(fixture);fixtureclasses=out/'fixture'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.desktop','-d',fixtureclasses,fixture],'compile-target-reference')
    probe=out/'ps4-minecraft-text-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',probe,'-C',fixtureclasses,'.'],'package-reference')
    text=run([JDK/'bin/java.exe','--limit-modules','java.base,java.desktop','--add-modules','java.desktop','--patch-module','java.desktop='+str(classes),'-cp',probe,'TextRuntimeProbe'],'source-host-text-reference');assert 'TEXT_RUNTIME_RESULT 22' in text,text
    modules=[*old['bootstrapModules'],*old['platformModules']]
    for suffix in ('a','b'):
        run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(modules),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=bind(out/'image-a/lib/modules');assert image['sha256']==bind(out/'image-b/lib/modules')['sha256']
    audit=HERE/'ImageCompare.java';bind(audit);tools=out/'tools';exports=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED']
    run([JDK/'bin/javac.exe',*exports,'-d',tools,audit],'compile-image-compare')
    audittext=run([JDK/'bin/java.exe',*exports,'-cp',tools,'ImageCompare',old['runtimeImage']['path'],image['path']],'compare-preserved-image-resources')
    result=dict(schema=1,status='source_text_classes_and_target_image_built',outputDirectory=str(out),sourceCommit=PIN,previousBuild=bind(basepath),runtimeImage=image,
        bootstrapModules=old['bootstrapModules'],platformModules=old['platformModules'],moduleArchives={p.stem:bind(p) for p in sorted(jmods.glob('*.jmod'))},
        desktopJmod=bind(desktop),classFiles=[bind(p) for p in sorted(classes.rglob('*.class'))],addedClassNames=sorted(added),referenceClosure=closure,
        fixture=bind(probe),fixtureChecks=22,sourceHostReferencePassed=True,targetImageByteAudit=audittext,independentlyLinkedImagesIdentical=True,
        newNativeBindings=0,hostClassesCopied=False,fullJavaDesktopImplemented=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()))
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),image=image,addedClasses=len(added),checks=22)))

if __name__=='__main__':main()
