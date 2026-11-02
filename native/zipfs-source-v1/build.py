"""Compile unchanged jdk.zipfs against target modules; separate host reference."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/java-zipfs-source-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-zipfs-source-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value
        inputs[value['path']]=value;return value
    def pinned(p):
        relative=Path(p).relative_to(SOURCE).as_posix();expected=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'rev-parse',PIN+':'+relative],text=True).strip()
        raw=Path(p).read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected;return bind(p)
    bind(__file__);imagepath=ROOT/'artifacts/java-audio-format-image-v2.json';bind(imagepath);image=json.loads(imagepath.read_text());assert image['sourceCommit']==PIN
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,name,negative=False):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,cwd=out,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedFailure=negative,log=bind(log)))
        assert (p.returncode!=0) if negative else p.returncode==0,str(log)
        return p.stdout+p.stderr
    jmods=out/'jmods';jmods.mkdir()
    for name,row in image['moduleArchives'].items():bind(row['path'],row);shutil.copyfile(row['path'],jmods/(name+'.jmod'));bind(jmods/(name+'.jmod'))
    source_root=SOURCE/'src/jdk.zipfs/share/classes';sources=sorted(source_root.rglob('*.java'));resources=sorted(p for p in source_root.rglob('*') if p.is_file() and p.suffix!='.java')
    for p in [*sources,*resources]:pinned(p)
    classes=out/'classes';headers=out/'headers'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-h',headers,'-d',classes,*sources],'compile-pinned-zipfs')
    assert not list(headers.rglob('*.h'))
    for p in resources:destination=classes/p.relative_to(source_root);destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,destination)
    classfiles=[bind(p) for p in sorted(classes.rglob('*.class'))];emitted=[bind(p) for p in sorted(classes.rglob('*')) if p.is_file()]
    legal=out/'legal';legal.mkdir()
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):pinned(SOURCE/name);shutil.copyfile(SOURCE/name,legal/name);bind(legal/name)
    jmod=out/'jdk.zipfs.jmod';run([JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',jmod],'create-source-zipfs-module');bind(jmod)
    shutil.copyfile(jmod,jmods/'jdk.zipfs.jmod')
    probe=HERE/'ZipfsRuntimeProbe.java';bind(probe);probeclasses=out/'probe'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','jdk.zipfs','-source','17','-target','17','-encoding','UTF-8','-d',probeclasses,probe],'compile-target-provider-fixture')
    jar=out/'ps4-zipfs-runtime-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',probeclasses,'.'],'package-fixture');bind(jar)
    passed=run([JDK/'bin/java.exe','-Xms32m','-Xmx32m','--limit-modules','java.base,jdk.zipfs','--add-modules','jdk.zipfs','--patch-module','jdk.zipfs='+str(classes),'-Djava.io.tmpdir='+str(out),'-cp',jar,'ZipfsRuntimeProbe'],'actual-source-provider-host-reference');assert 'ZIPFS_RESULT 32' in passed
    missing=run([JDK/'bin/java.exe','-Xms32m','-Xmx32m','--limit-modules','java.base','-Djava.io.tmpdir='+str(out),'-cp',jar,'ZipfsRuntimeProbe'],'reject-missing-provider',True);assert 'NoSuchElementException' in missing
    loader_map=SOURCE/'make/conf/module-loader-map.conf';pinned(loader_map);platform=loader_map.read_text().split('PLATFORM_MODULES=',1)[1].split('PLATFORM_MODULES_windows',1)[0];assert 'jdk.zipfs' in platform
    result=dict(schema=1,status='compiled_pinned_zipfs_module_and_passed_source_provider_host_reference',sourceCommit=PIN,outputDirectory=str(out),previousImageBuild=bind(imagepath),sourceFiles=len(sources),sourceResources=len(resources),
        moduleArchive=bind(jmod),classFiles=classfiles,emittedResources=emitted,generatedNativeHeaders=0,newNativeBindings=0,hostClassesCopied=False,intendedLoader='platform',loaderPolicySource=bind(loader_map),
        probeJar=bind(jar),probeChecks=32,actualSourceHostProviderExecuted=True,missingProviderRejected=True,targetModulesUsedForCompilation=True,targetRuntimeImageBuilt=False,integratedIntoGpu141=False,consoleTested=False,nativePlay=False,
        inputs=list(inputs.values()),commands=commands,scope='Separate unchanged source module and32-check source-patched host ZIP-provider create/write/read/reopen/close fixture. Existing target jmods used for compilation. No linked seven-module image, Orbis provider/syscall execution, actual Minecraft startup or game result.')
    for row in list(inputs.values()):assert binding(row['path'])==row
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),sourceFiles=len(sources),classes=len(classfiles))))

if __name__=='__main__':main()
