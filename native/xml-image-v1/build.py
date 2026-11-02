"""Source-built java.xml, preserving the existing four modules byte for byte.

Host execution uses only the source-built XML classes (patched into a host VM).
No host Java class is copied to the target image. Completed outputs are immutable.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
MODULES=['java.base','java.logging','java.management','java.xml','java.desktop','jdk.unsupported']
FAMILY={'jdk/internal/module/ModuleLoaderMap'+s+'.class' for s in ('','$Mapper','$Modules')}

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-xml-image-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-xml-image-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value,str(p)
        inputs[value['path']]=value;return value
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('java-logging-image-v1.json');libraries=read('minecraft-libraries-reference-v1.json')
    for row in old['inputs']:bind(row['path'],row)
    assert old['sourceCommit']==PIN and not old['hostClassesCopied']
    tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    def pinned(p):
        p=Path(p).resolve();raw=p.read_bytes().replace(b'\r\n',b'\n')
        assert blobs[p.relative_to(SOURCE).as_posix()]==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),str(p)
        return bind(p)
    env=dict(os.environ)
    for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
    def run(c,n,negative=False):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if len(subprocess.list2cmdline(c))>24000:
            response=out/(n+'.args');response.write_text('\n'.join('"'+a.replace('\\','/').replace('"','\\"')+'"' for a in c[1:])+'\n');bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)))
        assert (p.returncode!=0) if negative else p.returncode==0,str(log)
        return p.stdout+p.stderr
    jmods=out/'jmods';jmods.mkdir();oldout=Path(old['outputDirectory'])
    for name in old['bootstrapModules']:
        p=oldout/'jmods'/(name+'.jmod');bind(p);shutil.copyfile(p,jmods/p.name)
    root=SOURCE/'src/java.xml/share/classes';sources=sorted(root.rglob('*.java'))
    resources=sorted(p for p in root.rglob('*') if p.is_file() and p.suffix!='.java')
    for p in [*sources,*resources]:pinned(p)
    classes=out/'classes/java.xml';headers=out/'headers'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-h',headers,'-d',classes,*sources],'compile-pinned-xml')
    assert not list(headers.rglob('*.h')),'New native XML bindings require a separate port'
    for p in resources:
        dst=classes/p.relative_to(root);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    classfiles=[bind(p) for p in sorted(classes.rglob('*.class'))]
    allresources=[bind(p) for p in sorted(classes.rglob('*')) if p.is_file()]
    legal=out/'legal';legal.mkdir()
    for n in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):
        pinned(SOURCE/n);shutil.copyfile(SOURCE/n,legal/n);bind(legal/n)
    xmljmod=jmods/'java.xml.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',xmljmod],'create-xml-jmod');bind(xmljmod)
    # Log4j's real context lifecycle also requires these two JavaBeans types.
    # This explicitly limited java.desktop subset provides no AWT/Swing or
    # general desktop API claim. Both type implementations are pinned unchanged.
    beanroot=out/'bean-src';beanroot.mkdir();descriptor=beanroot/'module-info.java'
    descriptor.write_text('module java.desktop { exports java.beans; }\n');bind(descriptor)
    beansources=[SOURCE/'src/java.desktop/share/classes/java/beans'/n for n in ('PropertyChangeEvent.java','PropertyChangeListener.java')]
    for p in beansources:pinned(p)
    beans=out/'classes/java.desktop';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-d',beans,descriptor,*beansources],'compile-pinned-beans-subset')
    assert {p.relative_to(beans).as_posix() for p in beans.rglob('*.class')}=={'module-info.class','java/beans/PropertyChangeEvent.class','java/beans/PropertyChangeListener.class'}
    desktopjmod=jmods/'java.desktop.jmod';run([JDK/'bin/jmod.exe','create','--class-path',beans,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',desktopjmod],'create-beans-subset-jmod');bind(desktopjmod)
    generator=SOURCE/'make/jdk/src/classes/build/tools/module/GenModuleLoaderMap.java';template=SOURCE/'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java';config=SOURCE/'make/conf/module-loader-map.conf'
    for p in (generator,template,config):pinned(p)
    boot=config.read_text().split('BOOT_MODULES=',1)[1].split('PLATFORM_MODULES',1)[0];assert all(re.search(r'\b'+re.escape(n)+r'\b',boot) for n in MODULES)
    tools=out/'tools';run([JDK/'bin/javac.exe','-d',tools,generator],'compile-map-generator')
    generated=out/'map-src/jdk/internal/module/ModuleLoaderMap.java';generated.parent.mkdir(parents=True)
    run([JDK/'bin/java.exe','-cp',tools,'build.tools.module.GenModuleLoaderMap','-boot',','.join(MODULES),'-o',generated,template],'generate-five-module-map')
    text=generated.read_text();anchor='Set.of(new String[] { "" });';assert text.count(anchor)==1;generated.write_text(text.replace(anchor,'Set.of(new String[] { });'));bind(generated)
    extracted=out/'base-extracted';run([JDK/'bin/jmod.exe','extract','--dir',extracted,jmods/'java.base.jmod'],'extract-preserved-base')
    oldbase=out/'old-java.base.jmod';shutil.copyfile(jmods/'java.base.jmod',oldbase);bind(oldbase)
    loader=out/'classes/loader'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','--patch-module','java.base='+os.pathsep.join((str(extracted/'classes'),str(out/'map-src'))),'-source','17','-target','17','-XDstringConcat=inline','-d',loader,generated],'compile-map')
    assert {p.relative_to(loader).as_posix() for p in loader.rglob('*.class')}==FAMILY
    for n in FAMILY:bind(loader/n);shutil.copyfile(loader/n,extracted/'classes'/n)
    updated=out/'updated-java.base.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',extracted/'classes','--target-platform','freebsd-amd64','--module-version','17.0.20','--libs',extracted/'lib','--config',extracted/'conf','--legal-notices',extracted/'legal','--date','2026-07-21T00:00:00Z',updated],'create-five-module-base')
    shutil.copyfile(updated,jmods/'java.base.jmod')
    with zipfile.ZipFile(oldbase) as prior,zipfile.ZipFile(jmods/'java.base.jmod') as current:
        assert set(prior.namelist())==set(current.namelist());changed={n for n in prior.namelist() if prior.read(n)!=current.read(n)};assert changed and changed<={'classes/'+n for n in FAMILY}
    for suffix in ('a','b'):
        run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(MODULES),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=bind(out/'image-a/lib/modules');assert bind(out/'image-b/lib/modules')['sha256']==image['sha256']
    audit_source=HERE/'ImageAudit.java';bind(audit_source)
    exports=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED','--add-exports','java.base/jdk.internal.module=ALL-UNNAMED','--add-exports','java.base/jdk.internal.loader=ALL-UNNAMED']
    run([JDK/'bin/javac.exe',*exports,'-d',tools,audit_source],'compile-image-auditor')
    audits=[json.loads(run([JDK/'bin/java.exe',*exports,'-cp',tools,'ImageAudit',out/('image-'+s)/'lib/modules',old['runtimeImage']['path'],loader,classes,xmljmod,beans,desktopjmod],'audit-'+s)) for s in ('a','b')]
    assert audits[0]==audits[1] and audits[0]['addedResources']==len(allresources)+3
    probe=HERE/'XmlRuntimeProbe.java';bind(probe)
    cp=os.pathsep.join([libraries['probeJar']['path'],*[r['file']['path'] for r in libraries['libraries']]])
    probeclasses=out/'probe-classes';run([JDK/'bin/javac.exe','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-cp',cp,'-d',probeclasses,probe],'compile-xml-probe')
    jar=out/'ps4-xml-runtime-probe.jar';run([JDK/'bin/jar.exe','--create','--file',jar,'--date=2026-01-01T00:00:00Z','-C',probeclasses,'.'],'archive-probe');bind(jar)
    # Host java.desktop's descriptor also requires java.datatransfer. Do not
    # install the intentionally smaller target loader map into that host graph.
    # ImageAudit separately executes and verifies the exact target mapping.
    options=[JDK/'bin/java.exe','-Xmx32m','--limit-modules',','.join(MODULES),'--add-modules',','.join(MODULES),'--patch-module','java.xml='+str(classes),'--patch-module','java.desktop='+str(beans)]
    passed=run([*options,'-cp',str(jar)+os.pathsep+cp,'XmlRuntimeProbe'],'actual-source-xml-logging-reference');assert 'XML_RESULT 16' in passed
    missing=run([JDK/'bin/java.exe','--limit-modules',','.join(old['bootstrapModules']),'--add-modules',','.join(old['bootstrapModules']),'-cp',str(jar)+os.pathsep+cp,'XmlRuntimeProbe'],'reject-missing-xml',True)
    assert 'java.lang.NoClassDefFoundError' in missing and any(n in missing for n in ('org/xml/sax/','javax/xml/','org/w3c/dom/'))
    libtext=run([*options,'-cp',cp,'MinecraftLibrariesProbe'],'old-41-library-checks');libresult=json.loads(next(l.removeprefix('LIBRARY_RESULT ') for l in libtext.splitlines() if l.startswith('LIBRARY_RESULT ')));assert libresult==dict(passedMask=255,checks=41,failureTypes=['']*8)
    for row in list(inputs.values()):assert binding(row['path'])==row
    result=dict(schema=1,status='built_source_xml_image_with_preserved_runtime',sourceCommit=PIN,outputDirectory=str(out),previousBuild=bind(ROOT/'artifacts/java-logging-image-v1.json'),previousRuntimeImage=old['runtimeImage'],runtimeImage=image,bootstrapModules=MODULES,platformModules=[],xmlSources=len(sources),xmlSourceResources=len(resources),xmlClassFiles=classfiles,xmlResources=allresources,xmlJmod=bind(xmljmod),javaBaseJmod=bind(jmods/'java.base.jmod'),loaderMapClasses=[bind(loader/n) for n in sorted(FAMILY)],generatedLoaderMap=bind(generated),imageAudit=audits[0],independentlyLinkedImagesIdentical=True,hostClassesCopied=False,xmlNativeHeadersGenerated=0,beansSourceFiles=[bind(p) for p in beansources],beansClassFiles=[bind(p) for p in sorted(beans.rglob('*.class'))],beansSubsetJmod=bind(desktopjmod),beansModuleDescriptor=bind(descriptor),fullJavaDesktopImplemented=False,probeJar=bind(jar),probeChecks=16,missingXmlRejected=True,hostMinecraftLibraryReference=libresult,loggingConfiguration=old['loggingConfiguration'],inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,scope='Pinned-source java.xml and two unchanged JavaBeans event types in an explicitly limited java.desktop subset, plus sixteen-check DOM/SAX/StAX/XPath/transform/Log4j XML host fixture. No AWT/Swing/full desktop. Existing image resources preserved except loader/jlink metadata. No target execution, JNDI, external XML entity, game/world or performance claim.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),image=image,xmlClasses=len(classfiles))))
if __name__=='__main__':main()
