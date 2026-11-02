"""Add pinned source-built jdk.unsupported to the successful java.base image."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/unsupported-image')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[];env=os.environ.copy()
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def run(command,name):
        command=list(map(str,command));p=subprocess.run(command,capture_output=True,text=True,env=env,timeout=180)
        (out/(name+'.log')).write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode})
        if p.returncode:raise ValueError('Unsupported image build failed: '+str(out/(name+'.log')))
        return p.stdout
    bind(__file__);base=read(ROOT/'artifacts/openjdk-runtime-image.json');system=read(ROOT/'artifacts/openjdk-runtime-system-modules.json')
    if base['sourceCommit']!=b.PIN or system['sourceCommit']!=b.PIN:raise ValueError('Source image revision changed')
    bind(base['javaBaseJmod']['path'],base['javaBaseJmod']['sha256']);bind(system['runtimeImage']['path'],system['runtimeImage']['sha256'])
    source=b.SOURCE/'src/jdk.unsupported/share/classes';sources=sorted(source.rglob('*.java'))
    if len(sources)!=9:raise ValueError('Unexpected jdk.unsupported source list')
    for path in sources:bind(path)
    classes=out/'classes/jdk.unsupported';classes.mkdir(parents=True)
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',Path(base['directory'])/'classes',
        '-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-d',classes,*sources],'compile-unsupported')
    jmods=out/'jmods';jmods.mkdir();shutil.copyfile(base['javaBaseJmod']['path'],jmods/'java.base.jmod');bind(jmods/'java.base.jmod')
    unsupported=jmods/'jdk.unsupported.jmod'
    run([b.JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--date','2026-07-21T00:00:00Z',unsupported],'jmod-unsupported');bind(unsupported)
    for suffix in ('a','b'):
        run([b.JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules','java.base,jdk.unsupported','--output',out/('image-'+suffix),
            '--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
        run([b.JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
    image=out/'image-a/lib/modules';other=out/'image-b/lib/modules'
    if b.binding(image)['sha256']!=b.binding(other)['sha256']:raise ValueError('Module image is not reproducible')
    verifier=ROOT/'native/openjdk/unsupported-image-verify.java';bind(verifier)
    export=['--add-exports','java.base/jdk.internal.jimage=ALL-UNNAMED']
    run([b.JDK/'bin/javac.exe',*export,'-d',out/'tools',verifier],'compile-verifier')
    audits=[]
    for suffix in ('a','b'):
        audits.append(json.loads(run([b.JDK/'bin/java.exe',*export,'-cp',out/'tools','UnsupportedImageVerifier',
            out/('image-'+suffix)/'lib/modules',system['runtimeImage']['path'],classes],'audit-'+suffix)))
    if audits[0]!=audits[1]:raise ValueError('Reproduction audits differ')
    for path in classes.rglob('*.class'):bind(path)
    for tool in ('javac.exe','jmod.exe','jlink.exe','jimage.exe','java.exe'):bind(b.JDK/'bin'/tool)
    report={'schema':1,'status':'built_source_unsupported_image','sourceCommit':b.PIN,'outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'baseImage':system['runtimeImage'],
        'runtimeImage':{**bind(image),'bytes':image.stat().st_size},'javaBaseJmod':base['javaBaseJmod'],
        'unsupportedJmod':bind(unsupported),'sourceClassDirectory':str(classes),'audit':audits[0],
        'independentImagesIdentical':True,'hostClassesCopied':False,'consoleTested':False,'nativePlay':False}
    target=ROOT/'artifacts/openjdk-unsupported-image.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'imageBytes':image.stat().st_size,'audit':audits[0],'report':str(target)}))
if __name__=='__main__':main()
