"""Build pinned java.logging and a preserved four-module Orbis runtime image."""
from datetime import datetime,timezone
import hashlib,json,os,re,shutil,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
MODULES=['java.base','java.logging','java.management','jdk.unsupported']
FAMILY={'jdk/internal/module/ModuleLoaderMap'+suffix+'.class' for suffix in ('','$Mapper','$Modules')}

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/java-logging-image-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-logging-image-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in inputs:inputs[key]=binding(p)
        value=inputs[key]
        if row:assert value['path']==row['path'] and value['sha256']==row['sha256'] and ('bytes' not in row or value['bytes']==row['bytes']),str(p)
        return value
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);previous=read('java-management-image-v2.json');libraries=read('minecraft-libraries-reference-v1.json')
    assert previous['sourceCommit']==PIN and not previous['hostClassesCopied'] and libraries['expectedMask']==255 and libraries['expectedChecks']==41
    for row in previous['inputs']:bind(row['path'],row)
    bind(previous['runtimeImage']['path'],previous['runtimeImage'])
    for row in libraries['inputs']:bind(row['path'],row)
    git=['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE)]
    tree=subprocess.check_output([*git,'ls-tree','-r',PIN],text=True)
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    def pinned(p):
        p=Path(p).resolve();raw=p.read_bytes().replace(b'\r\n',b'\n')
        assert blobs[p.relative_to(SOURCE).as_posix()]==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),str(p)
        return bind(p)
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(command,name,rejected=False):
        command=list(map(str,command));bind(command[0]);p=subprocess.run(command,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(name=name,command=command,exitCode=p.returncode,log=bind(log)))
        assert (p.returncode!=0) if rejected else (p.returncode==0),str(log)
        return p.stdout+p.stderr if rejected else p.stdout
    sources=sorted((SOURCE/'src/java.logging/share/classes').rglob('*.java'))
    properties=sorted((SOURCE/'src/java.logging/share/classes').rglob('*.properties'))
    assert sources and len(properties)==11
    for p in [*sources,*properties]:pinned(p)
    legal=out/'legal';legal.mkdir()
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):
        pinned(SOURCE/name);shutil.copyfile(SOURCE/name,legal/name);bind(legal/name)
    tools=out/'tools';generator=SOURCE/'make/jdk/src/classes/build/tools/compileproperties/CompileProperties.java';pinned(generator)
    run([JDK/'bin/javac.exe','-d',tools,generator],'compile-pinned-properties-tool')
    generated=[]
    for p in properties:
        path=out/'gensrc'/p.relative_to(SOURCE/'src/java.logging/share/classes').with_suffix('.java');path.parent.mkdir(parents=True,exist_ok=True)
        run([JDK/'bin/java.exe','-cp',tools,'build.tools.compileproperties.CompileProperties',p,path,'java.util.ListResourceBundle'],'generate-'+p.stem)
        bind(path);generated.append(path)
    jmods=out/'jmods';jmods.mkdir()
    for name,key in [('java.base','javaBaseJmod'),('java.management','managementJmod'),('jdk.unsupported','unsupportedJmod')]:
        row=previous[key];bind(row['path'],row);shutil.copyfile(row['path'],jmods/(name+'.jmod'))
    logging_classes=out/'classes/java.logging';headers=out/'headers'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-h',headers,'-d',logging_classes,*sources,*generated],'compile-source-logging')
    classes=[bind(p) for p in sorted(logging_classes.rglob('*.class'))];assert classes and not list(headers.glob('*.h'))
    for row in classes:
        data=Path(row['path']).read_bytes();assert data[:4]==b'\xca\xfe\xba\xbe' and int.from_bytes(data[6:8],'big')==61
    config_source=SOURCE/'src/java.logging/share/conf/logging.properties';pinned(config_source)
    conf=out/'conf';conf.mkdir();shutil.copyfile(config_source,conf/'logging.properties');bind(conf/'logging.properties')
    logging_jmod=jmods/'java.logging.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',logging_classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--config',conf,'--legal-notices',legal,'--date','2026-07-21T00:00:00Z',logging_jmod],'create-logging-jmod');bind(logging_jmod)
    map_generator=SOURCE/'make/jdk/src/classes/build/tools/module/GenModuleLoaderMap.java';template=SOURCE/'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java';map_config=SOURCE/'make/conf/module-loader-map.conf'
    for p in (map_generator,template,map_config):pinned(p)
    boot=map_config.read_text().split('BOOT_MODULES=',1)[1].split('PLATFORM_MODULES',1)[0]
    assert all(re.search(r'\b'+re.escape(name)+r'\b',boot) for name in MODULES)
    run([JDK/'bin/javac.exe','-d',tools,map_generator],'compile-pinned-map-generator')
    generated_map=out/'map-src/jdk/internal/module/ModuleLoaderMap.java';generated_map.parent.mkdir(parents=True)
    run([JDK/'bin/java.exe','-cp',tools,'build.tools.module.GenModuleLoaderMap','-boot',','.join(MODULES),'-o',generated_map,template],'generate-four-module-map')
    text=generated_map.read_text();empty='Set.of(new String[] { "" });';assert text.count(empty)==1
    generated_map.write_text(text.replace(empty,'Set.of(new String[] { });'),encoding='utf-8');bind(generated_map)
    extracted=out/'base-extracted';run([JDK/'bin/jmod.exe','extract','--dir',extracted,previous['javaBaseJmod']['path']],'extract-preserved-base')
    old_map=out/'old-map';map_classes=out/'classes/loader'
    with zipfile.ZipFile(previous['javaBaseJmod']['path']) as old:
        for name in old.namelist():
            if not name.endswith('/'):assert old.read(name)==(extracted/name).read_bytes()
        for local in FAMILY:
            p=old_map/local;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old.read('classes/'+local));bind(p)
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','--patch-module','java.base='+os.pathsep.join((str(extracted/'classes'),str(out/'map-src'))),'-source','17','-target','17','-XDstringConcat=inline','-d',map_classes,generated_map],'compile-source-map')
    assert {p.relative_to(map_classes).as_posix() for p in map_classes.rglob('*.class')}==FAMILY
    for local in FAMILY:bind(map_classes/local);shutil.copyfile(map_classes/local,extracted/'classes'/local)
    updated_base=out/'updated-java.base.jmod'
    run([JDK/'bin/jmod.exe','create','--class-path',extracted/'classes','--target-platform','freebsd-amd64','--module-version','17.0.20','--libs',extracted/'lib','--config',extracted/'conf','--legal-notices',extracted/'legal','--date','2026-07-21T00:00:00Z',updated_base],'create-four-module-base')
    shutil.copyfile(updated_base,jmods/'java.base.jmod')
    with zipfile.ZipFile(previous['javaBaseJmod']['path']) as old,zipfile.ZipFile(jmods/'java.base.jmod') as new:
        assert set(old.namelist())==set(new.namelist());changed={n for n in old.namelist() if old.read(n)!=new.read(n)}
        assert changed and changed<={'classes/'+n for n in FAMILY}
    for suffix in ('a','b'):
        run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(MODULES),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=bind(out/'image-a/lib/modules');assert bind(out/'image-b/lib/modules')['sha256']==image['sha256']
    assert bind(out/'image-a/conf/logging.properties')['sha256']==bind(config_source)['sha256']
    exports=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED','--add-exports','java.base/jdk.internal.loader=ALL-UNNAMED','--add-exports','java.base/jdk.internal.module=ALL-UNNAMED']
    for name in ('ImageReference.java','LoggingReference.java'):bind(HERE/name)
    run([JDK/'bin/javac.exe',*exports,'-d',tools,HERE/'ImageReference.java',HERE/'LoggingReference.java'],'compile-reference-tools')
    audits=[json.loads(run([JDK/'bin/java.exe',*exports,'-cp',tools,'ImageReference',out/('image-'+suffix)/'lib/modules',previous['runtimeImage']['path'],map_classes,logging_classes,logging_jmod],'audit-'+suffix)) for suffix in ('a','b')]
    assert audits[0]==audits[1] and audits[0]['status']=='passed' and audits[0]['addedLoggingClasses']==len(classes)
    management_classes=Path(previous['managementJmod']['path']).parent.parent/'classes/java.management'
    assert management_classes.is_dir()
    base_args=[JDK/'bin/java.exe','--limit-modules',','.join(MODULES),'--add-modules',','.join(MODULES),'-Xmx64m','--patch-module','java.base='+str(map_classes),'--patch-module','java.logging='+str(logging_classes),'--patch-module','java.management='+str(management_classes)]
    log_result=json.loads(run([*base_args,'-cp',tools,'LoggingReference'],'source-logging-reference'));assert log_result==dict(status='passed',checks=11)
    management=json.loads(run([*base_args,'-cp',previous['reusedManagementJar']['path'],'ManagementProbe'],'management-with-logging-reference'));assert management==dict(status='passed',checks=19)
    cp=os.pathsep.join([libraries['probeJar']['path'],*[row['file']['path'] for row in libraries['libraries']]])
    output=run([*base_args,'-cp',cp,'MinecraftLibrariesProbe'],'minecraft-libraries-source-logging-reference')
    lines=[line.removeprefix('LIBRARY_RESULT ') for line in output.splitlines() if line.startswith('LIBRARY_RESULT ')];assert len(lines)==1
    library_result=json.loads(lines[0]);assert library_result==dict(passedMask=255,checks=41,failureTypes=['']*8)
    rejected=run([JDK/'bin/java.exe','--limit-modules',','.join(MODULES),'--add-modules',','.join(MODULES),'--patch-module','java.base='+str(old_map),'-cp',previous['reusedManagementJar']['path'],'ManagementProbe'],'reject-old-three-module-loader-map',True)
    assert 'prohibited package name: java.util.logging' in rejected
    for row in list(inputs.values()):assert binding(row['path'])==row
    report=dict(schema=1,status='built_source_logging_image_with_preserved_runtime',sourceCommit=PIN,outputDirectory=str(out),previousBuild=bind(ROOT/'artifacts/java-management-image-v2.json'),previousRuntimeImage=previous['runtimeImage'],runtimeImage=image,loggingSources=len(sources),loggingProperties=len(properties),loggingClassFiles=classes,loggingJmod=bind(logging_jmod),javaBaseJmod=bind(jmods/'java.base.jmod'),managementJmod=previous['managementJmod'],unsupportedJmod=previous['unsupportedJmod'],loggingConfiguration=bind(out/'image-a/conf/logging.properties'),loggingLegalFiles=[bind(p) for p in sorted(legal.iterdir())],generatedLoaderMap=bind(generated_map),loaderMapClasses=[bind(map_classes/n) for n in sorted(FAMILY)],bootstrapModules=MODULES,platformModules=[],imageAudit=audits[0],independentlyLinkedImagesIdentical=True,hostClassesCopied=False,loggingNativeHeadersGenerated=0,hostLoggingReference=log_result,hostManagementReference=management,hostMinecraftLibraryReference=library_result,oldThreeModuleMapRejectedForProhibitedLoggingPackage=True,inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,scope='Source-built java.logging and four-module loader metadata with full old-resource preservation. Actual source logging and official Minecraft libraries pass bounded host checks. No Orbis execution, socket/file logging support, game/world, TLS or performance claim.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],image=image,classes=len(classes),report=str(target))))

if __name__=='__main__':main()
