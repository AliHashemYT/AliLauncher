"""Compile pinned OpenJDK legacy bytecode verification for Orbis and real host JNI.

No verifier bypass or JAR rewriting. Host invalid-bytecode tests use an isolated
verification-disabled host process solely to expose malformed classes to the
actual upstream C verifier. Production verification remains enabled.
"""
from datetime import datetime, timezone
import hashlib, json, os, re, struct, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SOURCE = ROOT / '.deps/openjdk17-bsd'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK = ROOT / '.deps/openorbis-0.5.4'
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(p):
    p = Path(p).resolve()
    with p.open('rb') as f: sha = hashlib.file_digest(f, 'sha256').hexdigest()
    return dict(path=str(p), bytes=p.stat().st_size, sha256=sha)

def fixture(code, stack=1):
    # One public static ()I method, class version46, no stack-map attributes.
    def u2(x): return struct.pack('>H', x)
    def u4(x): return struct.pack('>I', x)
    def utf(x): return b'\x01' + u2(len(x)) + x.encode()
    cp = [utf('LegacyFixture'), b'\x07'+u2(1), utf('java/lang/Object'),
          b'\x07'+u2(3), utf('value'), utf('()I'), utf('Code')]
    body = u2(stack)+u2(0)+u4(len(code))+code+u2(0)+u2(0)
    return (b'\xca\xfe\xba\xbe'+u2(0)+u2(46)+u2(8)+b''.join(cp)+
            u2(0x21)+u2(2)+u2(4)+u2(0)+u2(0)+u2(1)+
            u2(9)+u2(5)+u2(6)+u2(1)+u2(7)+u4(len(body))+body+u2(0))

def main():
    target = ROOT/'artifacts/legacy-verifier-reference-v1.json'
    assert not target.exists(), 'Completed reference is immutable'
    out = Path('D:/PS4-Java-Builds/legacy-verifier-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []
    def bind(p, expected=None):
        x=binding(p)
        if expected: assert x == expected, str(p)
        inputs[x['path']]=x
        return x
    git=['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE)]
    blobs={l.split('\t')[1]:l.split('\t')[0].split()[2] for l in subprocess.check_output([*git,'ls-tree','-r',PIN],text=True).splitlines()}
    def pinned(p):
        p=Path(p); data=p.read_bytes().replace(b'\r\n',b'\n')
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blobs[p.relative_to(SOURCE).as_posix()]
        return bind(p)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+str(JDK/'bin/server')+os.pathsep+env.get('PATH','')
    for k in ('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        for line in p.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
        return p.stdout
    for p in (Path(__file__),HERE/'reference.c',HERE/'VerifierReference.java'):bind(p)
    src=SOURCE/'src/java.base/share/native/libverify/check_code.c';pinned(src)
    pinned(src.parent/'opcodes.in_out')
    headers=out/'headers';headers.mkdir()
    template=SOURCE/'src/java.base/share/native/include/classfile_constants.h.template'
    config=SOURCE/'make/conf/version-numbers.conf';pinned(template);pinned(config)
    text=template.read_text()
    for suffix in ('MAJOR','MINOR'):
        value=re.search(r'^DEFAULT_VERSION_CLASSFILE_'+suffix+r'=(\d+)',config.read_text(),re.M).group(1)
        text=text.replace('@@VERSION_CLASSFILE_'+suffix+'@@',value)
    constants=headers/'classfile_constants.h';constants.write_text(text);bind(constants)
    shared=[headers,SOURCE/'src/hotspot/share/include',SOURCE/'src/java.base/share/native/libjava',src.parent]
    target_flags=['--target=x86_64-pc-freebsd12-elf','-std=c11','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector','-DNDEBUG','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-DSTATIC_BUILD=1','-isysroot',SDK,'-isystem',SDK/'include']
    for d in [SOURCE/'src/java.base/share/native/include',SOURCE/'src/java.base/unix/native/include',SOURCE/'src/hotspot/os/posix/include',SOURCE/'src/java.base/unix/native/libjava',*shared]:target_flags+=['-I',d]
    obj=out/'check_code-orbis.o'
    run([LLVM/'clang.exe',*target_flags,'-H','-c',src,'-o',obj],'compile-actual-orbis-verifier');bind(obj)
    archive=out/'libverify-orbis.a';run([LLVM/'llvm-ar.exe','rcs',archive,obj],'archive-orbis');bind(archive)
    undefined=run([LLVM/'llvm-nm.exe','--undefined-only',obj],'target-undefined-symbols')
    defined=run([LLVM/'llvm-nm.exe','--defined-only',obj],'target-defined-symbols')
    assert 'VerifyClassForMajorVersion' in defined and 'JVM_GetMethodIxByteCode' in undefined
    host_flags=['-std=c11','-O2','-DNDEBUG','-DWIN32','-D_WIN32']
    for d in [JDK/'include',JDK/'include/win32',SOURCE/'src/hotspot/os/windows/include',SOURCE/'src/java.base/windows/native/libjava',*shared]:host_flags+=['-I',d]
    dll=out/'actual-verifier.dll'
    run([LLVM/'clang.exe',*host_flags,'-H','-shared',src,HERE/'reference.c',JDK/'lib/jvm.lib','-o',dll],'compile-host-real-jni-verifier');bind(dll)
    classes=out/'classes';run([JDK/'bin/javac.exe','-d',classes,HERE/'VerifierReference.java'],'compile-host-reference')
    library=json.loads((ROOT/'artifacts/minecraft-libraries-reference-v1.json').read_text());bind(ROOT/'artifacts/minecraft-libraries-reference-v1.json')
    joml=next(x['file'] for x in library['libraries'] if x['name']=='org.joml:joml:1.10.5');bind(joml['path'],joml)
    cp=str(classes)+os.pathsep+joml['path']
    positive=run([JDK/'bin/java.exe','-Xverify:all','-Xmx32m','-cp',cp,'VerifierReference',dll,'valid'],'valid-actual-joml')
    assert 'actual-upstream-valid-classes=4' in positive
    cases=[]
    for name,code,stack in [('valid-fixture',b'\x08\xac',1),('wrong-return',b'\x01\xac',1),('bad-branch',b'\xa7\x7f\xff',1),('stack-overflow',b'\x08\xac',0)]:
        p=out/(name+'.class');p.write_bytes(fixture(code,stack));bind(p)
        result=run([JDK/'bin/java.exe','-Xverify:none','-Xmx32m','-cp',cp,'VerifierReference',dll,name,p],name)
        assert 'actual-upstream-'+name+'=' in result
        cases.append(dict(name=name,expected=1 if name=='valid-fixture' else 0,fixture=bind(p)))
    report=dict(schema=1,status='compiled_orbis_and_passed_actual_legacy_verifier_host_jni',sourceCommit=PIN,outputDirectory=str(out),upstreamSource=bind(src),targetObject=bind(obj),targetArchive=bind(archive),hostLibrary=bind(dll),actualJomlClassesVerified=4,malformedBytecodeRejected=3,cases=cases,productionVerificationDisabled=False,jarRewritten=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Real upstream old-format bytecode verifier compiled for Orbis and executed through host JNI against four original JOML classes plus valid and invalid major46 fixtures. Host VM metadata/OS only; target integration and hardware pending.')
    for x in inputs.values():assert binding(x['path'])==x
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],report=str(target))))

if __name__=='__main__':main()
