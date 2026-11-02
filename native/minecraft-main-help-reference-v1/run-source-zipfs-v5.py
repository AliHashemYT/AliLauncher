"""Observe official1.20.1 Main --help on host Java with actual project JARs.

No game files are copied into source or packages. Host behavior is not Orbis
runtime evidence, and --help is not authenticated game/world startup.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,subprocess
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parents[2];JDK=ROOT/'.deps/jdk-17.0.16+8'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/minecraft-main-help-host-reference-v5.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-main-help-host-reference-v5')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[binding(__file__)]
    def read(name):p=ROOT/'artifacts'/name;inputs.append(binding(p));return json.loads(p.read_text())
    session=read('gpu-java-window-build-1.41.json');subset=read('java-audio-format-subset-v2.json');zipfs=read('java-zipfs-source-v1.json');oldpackage=read('gpu-java-package-1.40.json');inventory=read('minecraft-native-inventory-1.20.1.json')
    metadata_path=Path(inventory['source']['path']);inputs.append(binding(metadata_path));metadata=json.loads(metadata_path.read_text())
    assert inputs[-1]['sha256']==inventory['source']['sha256']
    client=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar';inputs.append(binding(client))
    assert client.stat().st_size==metadata['downloads']['client']['size'] and hashlib.sha1(client.read_bytes()).hexdigest()==metadata['downloads']['client']['sha1']
    bootstrap=Path(session['bootstrapSource']['path']);assert binding(bootstrap)==session['bootstrapSource'];inputs.append(binding(bootstrap))
    targets=bootstrap.read_text().split('"-Djava.class.path=',1)[1].split('"',1)[0].split(':')
    payloads={name:item['originalCompiledBinding'] for name,item in oldpackage['runtimePayloads'].items()};payloads.update(session['audioFormatPayloads'])
    jars=[str(client)]
    for name in targets:
        assert name.startswith('/app0/');row=payloads[name.removeprefix('/app0/')];assert binding(row['path'])==row;inputs.append(row);jars.append(row['path'])
    desktop=Path(subset['outputDirectory'])/'classes'
    for row in subset['classFiles']:assert binding(row['path'])==row;inputs.append(row)
    zipdir=Path(zipfs['outputDirectory'])/'classes'
    for row in zipfs['emittedResources']:assert binding(row['path'])==row;inputs.append(row)
    java=JDK/'bin/java.exe';inputs.append(binding(java));cp=os.pathsep.join(jars)
    command=[str(java),'-Xms32m','-Xmx128m','--limit-modules','java.base,java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.zipfs','--add-modules','java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.zipfs','--patch-module','java.desktop='+str(desktop),'--patch-module','jdk.zipfs='+str(zipdir),'-Xlog:class+load=info:file=source-provider-classes.log::filecount=0','-Djava.awt.headless=true','-Dio.netty.noUnsafe=true','-Dio.netty.noPreferDirect=true','-cp',cp,'net.minecraft.client.main.Main','--help']
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    timed_out=False
    try:
        p=subprocess.run(command,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60);code=p.returncode;stdout=p.stdout;stderr=p.stderr
    except subprocess.TimeoutExpired as error:
        timed_out=True;code=None;stdout=error.stdout or b'';stderr=error.stderr or b''
        if isinstance(stdout,bytes):stdout=stdout.decode('utf-8',errors='replace')
        if isinstance(stderr,bytes):stderr=stderr.decode('utf-8',errors='replace')
    assert len(stdout)+len(stderr)<1024*1024
    log=out/'official-main-help.log';log.write_text(stdout+stderr,encoding='utf-8')
    loadlog=out/'source-provider-classes.log';assert loadlog.is_file() and loadlog.stat().st_size<2*1024*1024
    loaded=[line for line in loadlog.read_text().splitlines() if 'jdk.nio.zipfs.ZipFileSystemProvider source:' in line]
    provider_path=unquote(urlsplit(loaded[0].split(' source: ',1)[1]).path).lstrip('/') if len(loaded)==1 else ''
    source_provider_loaded=bool(provider_path) and Path(provider_path).resolve()==zipdir.resolve()
    assert source_provider_loaded,loaded
    passed=code==0 and all(name in stdout for name in ('--gameDir','--accessToken','--username'))
    result=dict(schema=1,status='official_main_help_returned_on_host' if passed else 'official_main_help_host_attempt_failed_or_incomplete',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        outputDirectory=str(out),mainClass='net.minecraft.client.main.Main',arguments=['--help'],officialClient=binding(client),officialClientSha1=metadata['downloads']['client']['sha1'],
        command=command,exitCode=code,timedOut=timed_out,helpUsageVerified=passed,log=binding(log),hostMaximumHeapMiB=128,hostZipFileSystemModuleAdded=True,previous128MiBWithoutZipfsAttempt='artifacts/minecraft-main-help-host-reference-v2.json',previous32MiBAttempt='artifacts/minecraft-main-help-host-reference-v1.json',classpathEntryCount=len(jars),sourceDesktopSubset=subset['desktopJmod'],
        exceptionClassNames=sorted(set(re.findall(r'(?:java|javax|org|com)\.[A-Za-z0-9_.$]+(?:Exception|Error)',stdout+stderr))),
        hostJdk=True,sourceSubsetPatchedIntoHostVm=True,sourceZipfsPatchedIntoHostVm=True,sourceZipfsProviderLoaded=source_provider_loaded,sourceZipfsClassLoadLines=loaded,sourceZipfsBuild=binding(ROOT/'artifacts/java-zipfs-source-v1.json'),sourceZipfsClassLog=binding(loadlog),targetRuntimeImageExecuted=False,targetNativeBindingsExecuted=False,consoleTested=False,gameWorldStarted=False,authenticationTested=False,
        gameFilesRedistributed=False,gameJarPackaged=False,nativePlay=False,networkBehaviorMonitored=False,inputs=inputs,
        scope='Bounded --help attempt on host Windows Java17 with the actual candidate JAR order plus the unchanged official cached client. The source desktop subset and unchanged source ZIP module classes are patched; class-load evidence identifies the actual provider path. Other host modules/native APIs are desktop implementations. Success or failure is not PS4, game-world, authentication, JIT or performance evidence.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],report=str(target),exitCode=code,exceptions=result['exceptionClassNames'],log=str(log))))

if __name__=='__main__':main()
