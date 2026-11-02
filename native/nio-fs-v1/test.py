"""Test production filesystem validation/JNI using injected kernel responses."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nio_fs_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    report_path=ROOT/'artifacts/nio-fs-build-v1.json';build=json.loads(report_path.read_text())
    if build['status']!='compiled_and_strict_dependency_linked':raise ValueError('Target compilation required')
    out=Path('D:/PS4-Java-Builds/nio-fs-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);inputs={};commands=[]
    def bind(path,expected=None):
        row=b.b.binding(path,expected);inputs[row['path']]=row;return row
    bind(__file__);bind(Path(__file__).with_name('build.py'));bind(report_path)
    for row in build['inputs']:bind(row['path'],row['sha256'])
    bind(build['archive']['path'],build['archive']['sha256'])
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    env['PATH']=str(b.b.JDK/'bin')+os.pathsep+str(b.b.LLVM)+os.pathsep+env['PATH']
    def run(args,name):
        args=list(map(str,args));result=subprocess.run(args,env=env,capture_output=True,text=True,timeout=120)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
        commands.append({'name':name,'command':args,'exitCode':result.returncode,'log':str(log)})
        if result.returncode:raise RuntimeError(name+' failed: '+str(log))
        return result.stdout
    patch=out/'patch-java-base';image_path=ROOT/'artifacts/openjdk-runtime-image.json';image=json.loads(image_path.read_text());bind(image_path)
    src=Path(image['directory'])/'classes/java.base/sun/nio/fs/UnixException.class';bind(src)
    dst=patch/'sun/nio/fs/UnixException.class';dst.parent.mkdir(parents=True);shutil.copyfile(src,dst);bind(dst)
    fixtures=out/'policy-fixtures';fixtures.mkdir();policies=[]
    for name in ('default_local.policy','default_US_export.policy'):
        src=b.b.SOURCE/'src/java.base/share/conf/security/policy/unlimited'/name
        dst=fixtures/name;policies.append(bind(src));shutil.copyfile(src,dst);bind(dst)
    includes=[b.b.JDK/'include',b.b.JDK/'include/win32',Path(build['generatedHeader']['path']).parent,
              ROOT/'native/nio-fs-v1',ROOT/'native/libnio']
    flags=['-std=c++17','-O2','-g','-DPS4JVM_NIO_REFERENCE=1','-Wall','-Wextra','-Werror']
    for path in includes:flags+=['-I',path]
    sources=[ROOT/'native/nio-fs-v1/orbis_fs.cpp',ROOT/'native/nio-fs-v1/orbis_fs_jni.cpp',
             ROOT/'native/libnio/orbis_metadata.cpp',ROOT/'native/nio-fs-v1/reference_fixture.cpp']
    objects=[]
    compiler=b.b.LLVM/'clang++.exe';bind(compiler)
    for src in sources:
        bind(src);obj=out/(src.stem+'.o');run([compiler,*flags,'-c',src,'-o',obj],'compile-'+src.stem);bind(obj);objects.append(obj)
    exe=out/'nio-fs-reference.exe';run([compiler,*objects,'-o',exe],'link');bind(exe)
    for name in ('bin/server/jvm.dll','bin/java.dll'):bind(b.b.JDK/name)
    execution=run([exe,b.b.JDK/'bin/server/jvm.dll',patch,fixtures],'execute')
    match=re.search(r'NIO_FS_REFERENCE_PASS native=(\d+) total=(\d+) lifecycleStress=800 sourcePolicies=2 create=0 destroy=0',execution)
    if not match:raise ValueError('Missing completion marker')
    for row in list(inputs.values()):b.b.binding(row['path'],row['sha256'])
    result={'schema':1,'status':'passed_production_backend_and_actual_desktop_jni','sourceCommit':build['sourceCommit'],
            'outputDirectory':str(out),'buildReport':b.b.binding(report_path),'inputs':list(inputs.values()),
            'commands':commands,'execution':execution.strip(),'nativeChecks':int(match[1]),'totalChecks':int(match[2]),
            'concurrentDirectoryLifecycles':800,'sourcePolicyFixtures':policies,
            'actualDesktopJniExecuted':True,'exactSourcePolicyBytesReadThroughProductionJni':True,
            'sourceBuiltUnixExceptionClassUsed':True,'injectedKernelResponses':True,
            'hostFilesystemBackend':'Windows CreateFile/ReadFile/FindFirstFile adapter inside test fixture only',
            'kernelApiTargetUnitExecuted':False,'targetJniExecuted':False,'consoleTested':False,
            'defaultUnixProviderExecuted':False,'javaFilesStreamSupported':False,'cryptoPolicyLoadingSupported':False,
            'allBoundInputsUnchangedAfterTest':True,'nativePlayEnabled':False}
    text=json.dumps(result,indent=2)+'\n';path=ROOT/'artifacts/nio-fs-reference-v1.json';path.write_text(text,encoding='utf-8')
    (out/'reference-report.json').write_text(text,encoding='utf-8')
    print(json.dumps({'status':result['status'],'checks':int(match[2]),'report':str(path)}))

if __name__=='__main__':main()
