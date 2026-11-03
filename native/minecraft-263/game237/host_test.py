"""AliLauncher by AliHashemYT. Execute genuine libverify against real JOML46.

All host JNI helpers are confined to verifier_reference.cpp. They are never
packaged. Target code uses the real libjava helpers and real HotSpot exports.
"""
import json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from verifier import pinned_sources,registry_text

def main():
    out=output('minecraft263-verifier237-host');commands=[];sources,pin=pinned_sources()
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    baseline=json.loads((ROOT/'artifacts/minecraft263-game-build-v1.json').read_text(encoding='utf8'))
    original=next(Path(r['path']) for r in baseline['sources'] if Path(r['path']).name=='orbis_zero_builtin_java.cpp')
    registry=out/'registry.cpp';registry.write_text(registry_text(original),encoding='utf8')
    includes=[JDK.parent/'include',JDK.parent/'include/win32',SOURCE/'src/hotspot/share/include',SOURCE/'src/hotspot/os/windows/include',SOURCE/'src/java.base/share/native/libjava',SOURCE/'src/java.base/unix/native/libjava',SOURCE/'src/java.base/share/native/libverify',HERE/'game237',ROOT/'native/openjdk']
    flags=['-O2','-g','-DJNIEXPORT=',*sum((['-I',str(p)] for p in includes),[])]
    objects=[]
    for source in [sources[0],registry,HERE/'game237/verifier_bridge.cpp',HERE/'game237/verifier_reference.cpp']:
        obj=out/(source.stem+'.o');compiler=LLVM/('clang.exe' if source.suffix=='.c' else 'clang++.exe')
        checked([compiler,*flags,'-c',source,'-o',obj],'compile-host-'+source.stem);objects.append(obj)
    dll=out/'verifier-reference.dll'
    checked([LLVM/'clang++.exe','-shared','-static',*objects,JDK.parent/'lib/jvm.lib','-o',dll],'link-host-genuine-verifier')
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'))
    joml=next(r['file'] for r in content['files'] if r.get('coordinate','').startswith('org.joml:joml:'))
    assert bind(joml['path'])==joml
    classes=out/'classes';checked([JDK/'javac.exe','--release','25','-d',classes,HERE/'game237/Verifier237Reference.java'],'compile-host-verifier-driver')
    # Original synthetic classfile, deliberately wrong return type. The host
    # JVM must reject it with verification enabled; no game code is copied.
    u2=lambda v:struct.pack('>H',v);u4=lambda v:struct.pack('>I',v)
    utf=lambda s:b'\x01'+u2(len(s))+s.encode('ascii')
    cp=utf('InvalidLegacy237')+b'\x07'+u2(1)+utf('java/lang/Object')+b'\x07'+u2(3)+utf('wrong')+utf('()Ljava/lang/Object;')+utf('Code')
    code=u2(1)+u2(0)+u4(2)+b'\x03\xac'+u2(0)+u2(0)
    bad=out/'invalid-legacy.class';bad.write_bytes(b'\xca\xfe\xba\xbe'+u2(0)+u2(46)+u2(8)+cp+u2(0x21)+u2(2)+u2(4)+u2(0)+u2(0)+u2(1)+u2(9)+u2(5)+u2(6)+u2(1)+u2(7)+u4(len(code))+code+u2(0))
    text=checked([JDK/'java.exe','-Xverify:all','--enable-native-access=ALL-UNNAMED','-cp',str(classes)+';'+joml['path'],'Verifier237Reference',dll,bad],'execute-genuine-verifier-and-negative-legacy-class')
    assert 'VERIFIER237_REFERENCE_PASSED genuineNativeCalls=20' in text
    report('minecraft263-verifier-host-v237.json',dict(schema=1,status='genuine_C_verifier_host_checks_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,upstreamCommit=pin['commit'],upstreamCModified=False,genuineNativeVerifierCalls=20,realJomlClassesMajor=46,concurrentWorkers=4,invalidLegacyClassRejected=True,verificationDisabled=False,hostOnlyHelpersPackaged=False,joml=joml,physicalPS4Tested=False))
if __name__=='__main__':main()
