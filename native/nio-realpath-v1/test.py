"""Execute production adapters/JNI with injected kernel calls and real host JVM."""
from datetime import datetime, timezone
from pathlib import Path
import json, os, re, shutil, subprocess
from build import ROOT,HERE,LLVM,JDK,binding
def main():
    target=ROOT/'artifacts/nio-realpath-reference-v1.json';assert not target.exists()
    report=ROOT/'artifacts/nio-realpath-build-v1.json';build=json.loads(report.read_text())
    assert build['bindingCount']==1 and not build['libcChanged'] and not build['compatArchiveChanged']
    out=Path('D:/PS4-Java-Builds/nio-realpath-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value
        inputs[value['path']]=value;return value
    bind(__file__);bind(HERE/'build.py');bind(report)
    for row in build['inputs']:bind(row['path'],row)
    bind(build['archive']['path'],build['archive'])
    env=dict(os.environ);env['PATH']=str(JDK/'bin')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','')
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,capture_output=True,text=True,errors='replace',env=env,timeout=120)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    image_path=ROOT/'artifacts/openjdk-runtime-image.json';bind(image_path);image=json.loads(image_path.read_text());patch=out/'patch-java-base'
    for name in ('UnixFileAttributes','UnixFileKey','UnixException'):
        source=Path(image['directory'])/'classes/java.base/sun/nio/fs'/(name+'.class');bind(source)
        dest=patch/'sun/nio/fs'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);bind(dest)
    flags=['-std=c++17','-O2','-g','-DPS4JVM_MUTATION_REFERENCE=1','-Wall','-Wextra','-Werror',
        '-I',JDK/'include','-I',JDK/'include/win32','-I',Path(build['generatedHeader']['path']).parent]
    objects=[]
    for name in ('realpath.cpp','realpath_jni.cpp','reference_fixture.cpp'):
        source=HERE/name;bind(source);obj=out/(source.stem+'.o');run([LLVM/'clang++.exe',*flags,'-c',source,'-o',obj],'compile-'+source.stem);bind(obj);objects.append(obj)
    exe=out/'reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe)
    bind(JDK/'bin/server/jvm.dll');bind(JDK/'bin/java.dll')
    execution=run([exe,JDK/'bin/server/jvm.dll',patch,out],'execute')
    match=re.fullmatch(r'NIO_REALPATH_REFERENCE_PASS native=(\d+) total=(\d+) create=0 destroy=0\s*',execution);assert match,execution
    for row in inputs.values():assert binding(row['path'])==row
    value=dict(schema=1,status='passed_checked_realpath_and_actual_desktop_jni',outputDirectory=str(out),build=bind(report),
        nativeChecks=int(match[1]),checks=int(match[2]),actualDesktopJniExecuted=True,sourceBuiltUnixAttributeClasses=True,byteArrayJniVerified=True,
        componentTraversalBodyExecutedWithInjectedMetadata=True,injectedKernelCalls=True,realWindowsFilesystemLifecycle=False,
        kernelLstatHardwareVerified=False,posixPermissionSemanticsHardwareVerified=False,fullUnixProviderOnHost=False,
        consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,execution=execution.strip(),
        scope='Actual production canonicalizer and JNI byte arrays/UnixException on the desktop JVM. Checked prefix existence, directory semantics, dots, missing prefixes, explicit symlink rejection, raw UTF8, bounds and cleanup. Metadata is injected; no PS4/default Unix provider/full POSIX realpath claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],checks=value['checks'],report=str(target))))
if __name__=='__main__':main()
