"""Compile a source-built API metadata probe and test it with desktop Java only."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

spec=importlib.util.spec_from_file_location('nio_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    out=Path('D:/PS4-Java-Builds/libnio-java-probe')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); classes=out/'classes';fixtures=out/'fixtures';fixtures.mkdir()
    inputs={};commands=[]
    def record(path):
        row=b.binding(path);inputs[row['path']]=row;return row
    source=record(Path(__file__).with_name('metadata-bootstrap.java'));record(__file__)
    image_path=b.ROOT/'artifacts/openjdk-runtime-image.json';record(image_path);image=json.loads(image_path.read_text())
    if image['sourceCommit']!=b.PIN or image['imageClassVerification']['status']!='passed':raise ValueError('Unverified source-built API')
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(args,name,success=True):
        args=list(map(str,args));result=subprocess.run(args,capture_output=True,text=True,env=env,cwd=fixtures,timeout=30)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr)
        commands.append({'name':name,'command':args,'exitCode':result.returncode,'log':str(log)})
        if success and (result.returncode or 'NIO_BASIC_SHAPE_PASS 7' not in result.stdout and name!='compile'):
            raise ValueError('Required execution failed: '+str(log))
        if not success and (not result.returncode or 'NIO_METADATA_PASS' in result.stdout or
                not any(marker in result.stderr for marker in ('java.lang.AssertionError:', 'java.nio.file.NoSuchFileException:'))):
            raise ValueError('Invalid metadata accepted or unexpected failure: '+name)
        return result
    javac=b.JDK/'bin/javac.exe';java=b.JDK/'bin/java.exe';record(javac);record(java)
    run([javac,'--system','none','--module-path',Path(image['directory'])/'classes','--add-modules','java.base',
        '-source','17','-target','17','-d',classes,source['path']],'compile')
    bytecode=record(classes/'Ps4NioMetadataProbe.class')
    a=fixtures/'first.bin';c=fixtures/'second.bin';a.write_bytes(bytes(range(256))*32+b'x');c.write_bytes(b'z'*4097)
    record(a);record(c)
    options=[java,'-Dsun.nio.fs.chdirAllowed=true','-Duser.dir='+str(fixtures),'-cp',classes,'Ps4NioMetadataProbe']
    run([*options,a,c,8193,4097,'basic'],'basic-shape-success')
    full=run([*options,a,c,8193,4097],'null-file-key-rejected',False)
    if 'Stable, distinct filesystem identities required' not in full.stderr:
        raise ValueError('Expected Windows provider null file-key rejection')
    for name,args in [('wrong-first-size',[a,c,8192,4097]),('wrong-second-size',[a,c,8193,4096]),
        ('same-file-identity',[a,a,8193,8193]),('missing-second',[a,fixtures/'absent.bin',8193,4097]),
        ('relative-input',['first.bin',c,8193,4097]),('nonpositive-size',[a,c,0,4097])]:run([*options,*args],name,False)
    run([java,'-cp',classes,'Ps4NioMetadataProbe',a,c,8193,4097],'missing-resolution-policy',False)
    unix=b.SOURCE/'src/java.base/unix/classes/sun/nio/fs/UnixFileSystem.java';record(unix)
    text=unix.read_text()
    if not ('if (chdirAllowed)' in text and 'this.needToResolveAgainstDefaultDirectory = true;' in text and
            'byte[] cwd = UnixNativeDispatcher.getcwd();' in text):raise ValueError('Pinned explicit directory branch changed')
    # Bind the relevant compiled API classes, not any desktop class copy.
    for name in ('BasicFileAttributes','FileTime'):
        record(Path(image['directory'])/'classes/java.base/java/nio/file/attribute'/(name+'.class'))
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_probe','sourceCommit':b.PIN,'source':source,'classFile':bytecode,
        'compileAgainstSourceBuiltApi':True,'hostClassesCopied':False,'expectedReturn':63,
        'method':{'name':'runMetadata','descriptor':'(Ljava/lang/String;Ljava/lang/String;JJ)I'},
        'desktopCasesPassed':9,'desktopRejectionCasesPassed':8,'commands':commands,'inputs':list(inputs.values()),
        'desktopBasicFileShapeVerified':True,'fullMetadataProbeSucceeded':False,'windowsNullFileKeysRejected':True,
        'resolutionPolicy':'Pinned UnixFileSystem chdirAllowed=true resolves relative paths against explicit absolute user.dir; does not query or fabricate process cwd',
        'desktopProvider':'Windows default provider, real desktop filesystem; not the target Unix/NIO JNI adapter',
        'consoleTested':False,'targetJniExecuted':False,'javaNioMetadataVerifiedOnPs4':False,'jarClasspathVerifiedOnPs4':False,
        'scope':'Independent metadata Java probe compiled against source-built API; basic desktop file shapes pass, full identity proof correctly rejects Windows null file keys. Eight rejection executions; no successful full metadata path or PS4 execution evidence'}
    path=b.ROOT/'artifacts/libnio-java-probe-reference.json';path.write_text(json.dumps(report,indent=2)+'\n')
    (out/'reference-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'cases':9,'rejections':8,'fullMetadataProbeSucceeded':False,'classFile':bytecode,'report':str(path)}))

if __name__=='__main__':main()
