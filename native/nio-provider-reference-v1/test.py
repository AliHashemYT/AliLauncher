"""Execute pinned BSD Files/provider classes with the real production JNI.

Only kernel calls are injected on Windows. No default-provider, channel, JVM
port, logging regression fix or target execution claim is made by this test.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess,re
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SOURCE=ROOT/'.deps/openjdk17-bsd'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/nio-provider-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-provider-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,expected=None):
        row=binding(p)
        if expected:assert row==expected,str(p)
        inputs[row['path']]=row;return row
    def read(name):p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);fs=read('nio-fs-build-v1.json');metadata=read('java-nio-native-build.json') if (ROOT/'artifacts/java-nio-native-build.json').exists() else None
    image=read('openjdk-runtime-image.json');classes=Path(image['directory'])/'classes/java.base'
    patch=out/'patch';(patch/'sun/nio/fs').mkdir(parents=True)
    for src in sorted((classes/'sun/nio/fs').glob('*.class')):
        if src.name.startswith(('DefaultFileSystemProvider','PlatformFileSystem')):continue
        bind(src);dst=patch/'sun/nio/fs'/src.name;shutil.copyfile(src,dst);bind(dst)
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(JDK/'bin')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert not p.returncode,str(log);return p.stdout
    src=HERE/'ProviderReference.java';bind(src)
    run([JDK/'bin/javac.exe','--patch-module','java.base='+str(patch)+os.pathsep+str(HERE),'-d',patch,src],'compile-java')
    for p in patch.rglob('ProviderReference*.class'):bind(p)
    fixtures=out/'policies';fixtures.mkdir()
    for name in ('default_local.policy','default_US_export.policy'):
        src=SOURCE/'src/java.base/share/conf/security/policy/unlimited'/name;bind(src);dst=fixtures/name;shutil.copyfile(src,dst);bind(dst)
    includes=[JDK/'include',JDK/'include/win32',Path(fs['generatedHeader']['path']).parent,ROOT/'native/nio-fs-v1',ROOT/'native/libnio',SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/windows/native/libjava',SOURCE/'src/hotspot/share/include',SOURCE/'src/hotspot/os/windows/include']
    flags=['-std=c++17','-O2','-DPS4JVM_NIO_REFERENCE=1','-Wall','-Wextra','-Werror']
    for p in includes:flags+=['-I',p]
    sources=[ROOT/'native/nio-fs-v1/orbis_fs.cpp',ROOT/'native/nio-fs-v1/orbis_fs_jni.cpp',ROOT/'native/libnio/orbis_metadata.cpp',ROOT/'native/libnio/orbis_metadata_jni.cpp',HERE/'fixture.cpp']
    objects=[]
    for src in sources:
        bind(src);obj=out/(src.stem+'.o');run([LLVM/'clang++.exe',*flags,'-c',src,'-o',obj],'compile-'+src.stem);bind(obj);objects.append(obj)
    exe=out/'provider-reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe)
    for p in (JDK/'bin/server/jvm.dll',JDK/'bin/java.dll'):bind(p)
    execution=run([exe,JDK/'bin/server/jvm.dll',patch,fixtures],'execute')
    match=re.search(r'BSD_PROVIDER_REFERENCE_PASS java=(\d+) native=(\d+) opens=(\d+) closes=(\d+)',execution);assert match
    for row in inputs.values():assert binding(row['path'])==row
    report=dict(schema=1,status='passed_pinned_bsd_directory_provider_with_production_jni_host_reference',outputDirectory=str(out),javaChecks=int(match[1]),nativeChecks=int(match[2]),directoryOpens=int(match[3]),directoryCloses=int(match[4]),inputs=list(inputs.values()),commands=commands,sourceClassBytesUnchanged=True,productionJniExecuted=True,kernelCallsInjected=True,defaultProviderChanged=False,channelOperationsTested=False,log4jRegressionFixed=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],javaChecks=report['javaChecks'],nativeChecks=report['nativeChecks'],report=str(target))))
if __name__=='__main__':main()
