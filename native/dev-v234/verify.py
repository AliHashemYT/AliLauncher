#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Exercise the personal private recovery changes; production policy is unchanged. By default the complete bridge is built from
tracked source/pinned public APIs. This is NOT a whole native runtime/PKG build.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys
ROOT=Path(__file__).resolve().parents[2];PRIVATE=Path(__file__).parent;HERE=ROOT/'native/alpha'

def bind(path):
    with path.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':path.stat().st_size,'sha256':sha}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private-personal',action='store_true',help='Explicit personal test only; not authorized for distribution')
    p.add_argument('--dependency-bridge',type=Path,help='Optional explicit bridge override; default builds the full bridge from source')
    p.add_argument('--fetch',action='store_true',help='Fetch missing pinned public bridge compile dependencies')
    p.add_argument('--cache',type=Path,default=ROOT/'.deps/alpha-downloads')
    p.add_argument('--jdk',type=Path,default=ROOT/'.deps/jdk-17.0.16+8')
    p.add_argument('--compiler',type=Path,default=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe')
    p.add_argument('--toolchain',type=Path,default=ROOT/'.deps/openorbis-0.5.4');a=p.parse_args()
    if not a.private_personal:raise ValueError('Explicit --private-personal selection required')
    from private_config import validate_capsule
    validate_capsule((PRIVATE/'private-personal.ini').read_text(encoding='utf8'))
    if a.dependency_bridge is not None:raise ValueError('Private recovery requires a complete source-built bridge')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);steps=[];env=dict(os.environ)
    for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(key,None)
    complete_bridge=None
    if a.dependency_bridge is None:
        import build_bridge
        complete_bridge=build_bridge.build(a.jdk.resolve(),a.cache.resolve(),out/'bridge','alpha',a.fetch)
        a.dependency_bridge=out/'bridge/ps4-real-minecraft-launch.jar'
    def run(label,command):
        r=subprocess.run(list(map(str,command)),env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
        log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8')
        steps.append({'step':label,'exitCode':r.returncode,'log':bind(log)})
        if r.returncode:raise RuntimeError(label+' failed; inspect '+str(log))
        print(label+' passed',flush=True)
    base=ROOT/'native/launcher-v231';sources=[*HERE.glob('services/*.java'),*HERE.glob('auth/*.java'),
        base/'services/Json.java',base/'services/TrustedHttps.java',base/'services/ContentLibrary.java',base/'services/ServicesReference.java']
    sources=[PRIVATE/'auth/AccountSession.java' if s.name=='AccountSession.java' else s for s in sources]
    sources += [PRIVATE/'auth/NativeAccountUi.java',PRIVATE/'auth/ScopedSessionReference.java',PRIVATE/'auth/ClientSession.java',PRIVATE/'AuthReference.java',PRIVATE/'AuthFailureReference.java']
    classes=out/'classes';jdk=a.jdk/'bin'
    run('compile-alpha-java',[jdk/'javac.exe','--release','17','-encoding','UTF-8','-cp',a.dependency_bridge,'-d',classes,*sources])
    cp=str(classes)+os.pathsep+str(a.dependency_bridge)
    run('existing-service-regressions',[jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.services.ServicesReference',out/'service-fixture'])
    run('download-asset-recovery',[jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.services.AlphaInstallReference',out/'install-fixture'])
    run('first-run-public-defaults',[jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.FirstRunReference',out/'account-fixture'])
    run('existing-auth-regressions',[jdk/'java.exe','-Dps4java.trustStore='+str(a.jdk/'lib/security/cacerts'),'-Xverify:all','-cp',cp,'org.ps4java.auth.AuthReference',out/'auth-regression-fixture'])
    run('auth-failure-preservation',[jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.AuthFailureReference'])
    run('scoped-encrypted-session-lifecycle',[jdk/'java.exe','-Xverify:all','-cp',cp,'org.ps4java.auth.ScopedSessionReference',out/'private-auth-fixture',PRIVATE/'private-personal.ini'])
    run('production-auth-distribution-policy',[sys.executable,ROOT/'tests/auth_policy_tests.py'])
    run('private-capsule-boundaries',[sys.executable,PRIVATE/'private_config.py','--selftest'])
    run('private-native-account-guards',[sys.executable,PRIVATE/'test_native.py','--output',out/'private-native-fixture'])
    run('client-scoped-native-storage',[sys.executable,PRIVATE/'test_storage.py','--output',out/'scoped-native-fixture'])
    run('compile-dns-host',[a.compiler,'-std=c++17','-O2','-DALI_DNS_PARSE_ONLY',HERE/'network/dns_config.cpp',HERE/'network/reference.cpp','-o',out/'dns-reference.exe'])
    run('dns-policy-boundaries',[out/'dns-reference.exe'])
    for name in ['dns_config','dns_wrap']:
        run('compile-orbis-'+name,[a.compiler,'--target=x86_64-pc-freebsd12-elf','-std=c++17','-fPIC','-fno-exceptions','-fno-rtti','-D__ORBIS__','--sysroot='+str(a.toolchain),
            '-isystem',a.toolchain/'include','-isystem',a.toolchain/'include/c++/v1','-c',HERE/'network'/(name+'.cpp'),'-o',out/(name+'.o')])
    result={'schema':1,'status':'pc_source_checks_passed','physicalPs4':False,'pkgBuilt':False,'freshCloneBuildProven':False,
        'verificationScript':bind(Path(__file__)),
        'privatePersonalChecksPassed':True,'privatePersonalAuthentication':True,'privateAccountMemoryOnly':False,'clientScopedEncryptedStorage':True,'distributionPermitted':False,'completeBridgeBuiltFromSource':complete_bridge is not None,'providedBridgeOverride':complete_bridge is None,
        'dependencyBridge':bind(a.dependency_bridge),'sources':{s.relative_to(ROOT).as_posix():bind(s) for s in sources+list((HERE/'network').glob('*')) if s.is_file()},
        'steps':steps,'limitations':(['Explicit provided bridge used as compile/runtime dependency.'] if complete_bridge is None else ['Complete bridge compiled from tracked source and pinned public APIs.'])+[
            'Does not prove whole-native-runtime reproducibility.',
            'Host fixtures use synthetic content, not Minecraft or a Microsoft account.',
            'Orbis objects compiled only; alpha engine linkage and physical execution pending.']}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
