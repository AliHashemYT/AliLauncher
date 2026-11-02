"""Compose a separate eight-module candidate with source EC platform mapping.

Checks actual module/image bytes; binds historical reports without rehashing
their entire source trees. Later combined staging must verify those separately.
No changes to1.49, no VM archive build, and no console execution.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
FAMILY={'jdk/internal/module/ModuleLoaderMap'+suffix+'.class' for suffix in ('','$Mapper','$Modules')}

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-ec-image-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-ec-image-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def read(name):p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    def pinned(p):
        relative=Path(p).relative_to(SOURCE).as_posix();expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse',PIN+':'+relative],text=True).strip()
        data=Path(p).read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected;return bind(p)
    bind(__file__);old=read('java-zipfs-image-v2.json');zipfs=read('java-ec-source-v1.json')
    assert zipfs['targetBaseImageBuild']==bind(ROOT/'artifacts/java-zipfs-image-v2.json') and zipfs['newNativeBindings']==0 and zipfs['referenceChecks']==23
    assert old['sourceCommit']==zipfs['sourceCommit']==PIN
    bind(old['runtimeImage']['path'],old['runtimeImage'])
    for row in [zipfs['moduleArchive'],*zipfs['inputs']]:bind(row['path'],row)
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,name,negative=False):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedFailure=negative,log=bind(log)))
        assert (p.returncode!=0) if negative else p.returncode==0,str(log)
        return p.stdout+p.stderr
    boot=old['bootstrapModules'];platform=['jdk.zipfs','jdk.crypto.ec'];modules=[*boot,*platform]
    assert old['platformModules']==['jdk.zipfs']
    jmods=out/'jmods';jmods.mkdir()
    for name,row in {**old['moduleArchives'],'jdk.crypto.ec':zipfs['moduleArchive']}.items():bind(row['path'],row);shutil.copyfile(row['path'],jmods/(name+'.jmod'));bind(jmods/(name+'.jmod'))
    generator=SOURCE/'make/jdk/src/classes/build/tools/module/GenModuleLoaderMap.java';template=SOURCE/'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java';config=SOURCE/'make/conf/module-loader-map.conf'
    for p in (generator,template,config):pinned(p)
    configuration=config.read_text();assert all(name in configuration.split('PLATFORM_MODULES=',1)[1].split('PLATFORM_MODULES_windows',1)[0] for name in platform)
    tools=out/'tools';run([JDK/'bin/javac.exe','-d',tools,generator],'compile-map-generator')
    generated=out/'map-source/jdk/internal/module/ModuleLoaderMap.java';generated.parent.mkdir(parents=True)
    run([JDK/'bin/java.exe','-cp',tools,'build.tools.module.GenModuleLoaderMap','-boot',','.join(boot),'-platform',','.join(platform),'-o',generated,template],'generate-eight-module-map');bind(generated)
    assert 'Set.of(new String[] { "" });' not in generated.read_text()
    extracted=out/'base-extracted';run([JDK/'bin/jmod.exe','extract','--dir',extracted,jmods/'java.base.jmod'],'extract-base')
    original_base=out/'original-java.base.jmod';shutil.copyfile(jmods/'java.base.jmod',original_base);bind(original_base)
    loader=out/'loader-classes';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','--patch-module','java.base='+os.pathsep.join((str(extracted/'classes'),str(out/'map-source'))),'-source','17','-target','17','-XDstringConcat=inline','-d',loader,generated],'compile-target-loader-map')
    assert {p.relative_to(loader).as_posix() for p in loader.rglob('*.class')}==FAMILY
    for name in FAMILY:bind(loader/name);shutil.copyfile(loader/name,extracted/'classes'/name)
    updated=out/'updated-java.base.jmod';run([JDK/'bin/jmod.exe','create','--class-path',extracted/'classes','--target-platform','freebsd-amd64','--module-version','17.0.20','--libs',extracted/'lib','--config',extracted/'conf','--legal-notices',extracted/'legal','--date','2026-07-21T00:00:00Z',updated],'create-updated-base');bind(updated)
    with zipfile.ZipFile(original_base) as a,zipfile.ZipFile(updated) as b:
        assert set(a.namelist())==set(b.namelist());changed=sorted(name for name in a.namelist() if a.read(name)!=b.read(name));assert changed and set(changed)<={'classes/'+name for name in FAMILY}
    final_jmods=out/'final-jmods';final_jmods.mkdir()
    for initial in sorted(jmods.glob('*.jmod')):
        source=updated if initial.name=='java.base.jmod' else initial
        shutil.copyfile(source,final_jmods/initial.name);bind(final_jmods/initial.name)
    jmods=final_jmods
    for suffix in ('a','b'):
        run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(modules),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=bind(out/'image-a/lib/modules');assert bind(out/'image-b/lib/modules')['sha256']==image['sha256']
    audit=HERE/'ImageAudit.java';bind(audit);exports=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED','--add-exports','java.base/jdk.internal.module=ALL-UNNAMED','--add-exports','java.base/jdk.internal.loader=ALL-UNNAMED']
    run([JDK/'bin/javac.exe',*exports,'-d',tools,audit],'compile-auditor')
    classes=Path(zipfs['outputDirectory'])/'classes';command=[JDK/'bin/java.exe',*exports,'-cp',tools,'ImageAudit',out/'image-a/lib/modules',old['runtimeImage']['path'],classes,zipfs['moduleArchive']['path'],loader]
    image_position=len(exports)+4;audits=[]
    for suffix in ('a','b'):
        c=list(command);c[image_position]=out/('image-'+suffix)/'lib/modules';audits.append(json.loads(run(c,'audit-'+suffix)))
    assert audits[0]==audits[1]
    negative=run([JDK/'bin/java.exe',*exports,'-cp',tools,'ImageAudit','map',Path(old['outputDirectory'])/'jmods'], 'reject-invalid-loader-directory',True)
    assert 'ClassNotFoundException' in negative
    old_loader=out/'old-loader';old_loader.mkdir()
    with zipfile.ZipFile(original_base) as z:
        for name in FAMILY:p=old_loader/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read('classes/'+name));bind(p)
    negative=run([JDK/'bin/java.exe',*exports,'-cp',tools,'ImageAudit','map',old_loader],'reject-old-seven-module-map',True);assert 'loader sets' in negative
    mutation=out/'mutated-zipfs';shutil.copytree(classes,mutation);p=mutation/'sun/security/ec/SunEC.class';data=bytearray(p.read_bytes());data[-1]^=1;p.write_bytes(data);bind(p)
    wrong=list(command);wrong[image_position+2]=mutation;negative=run(wrong,'reject-mismatched-provider-byte',True);assert 'new class' in negative
    result=dict(schema=1,status='built_ec_image_with_platform_loader_and_exact_resource_audit',sourceCommit=PIN,outputDirectory=str(out),previousBuild=bind(ROOT/'artifacts/java-zipfs-image-v2.json'),sourceModuleBuild=bind(ROOT/'artifacts/java-ec-source-v1.json'),previousRuntimeImage=old['runtimeImage'],runtimeImage=image,
        bootstrapModules=boot,platformModules=platform,moduleArchives={p.stem:bind(p) for p in sorted(jmods.glob('*.jmod'))},generatedLoaderMap=bind(generated),loaderMapClasses=[bind(loader/name) for name in sorted(FAMILY)],baseJmodChangedEntries=changed,
        imageAudit=audits[0],independentlyLinkedImagesIdentical=True,negativeCases=3,hostClassesCopied=False,newNativeBindings=0,oldModuleResourcesPreserved=True,completeHistoricalSourceClosureReverified=False,
        sourceProviderHostReference=bind(ROOT/'artifacts/java-ec-source-v1.json'),sourceProviderHostChecks=23,vmArchiveBuilt=False,consoleTested=False,integratedIntoGpu149=False,secureEntropyVerified=False,tlsVerifiedOnPs4=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,
        scope='Separate eight-module candidate: preserves the existing seven-module resources and adds pinned platform jdk.crypto.ec. Two linked images match; actual source classes, module metadata and platform-loader mapping are audited. Historical source closure is not wholly rehashed here. No VM image gate updated, GPU1.49 change, target execution, secure entropy, TLS, account/game/JIT/performance or independent cryptographic certification.')
    for row in list(inputs.values()):assert binding(row['path'])==row
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),image=image,audit=audits[0])))

if __name__=='__main__':main()
