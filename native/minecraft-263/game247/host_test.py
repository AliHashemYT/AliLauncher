"""AliLauncher by AliHashemYT. Actual JNI boundary, public TLS and path tests."""
import json,os,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
def main():
    out=output('minecraft263-host247');commands=[];game=json.loads((ROOT/'artifacts/minecraft263-game-build-v246.json').read_text(encoding='utf8'))
    byTarget={r['target']:r['file'] for r in game['preflight']};jars=[byTarget[t] for t in game['classpath']]
    for r in jars:assert bind(r['path'])==r
    cp=os.pathsep.join(r['path'] for r in jars);classes=out/'classes'
    def checked(c,label):
        r=run(c,out,label,120);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    sources=[HERE/'game247'/n for n in ['StartupFailure247.java','NetworkStartup247.java','FailureReference247.java']]
    checked([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,*sources],'compile-actual-discovery-and-structural-failure-references')
    dll=out/'pending-exception247.dll'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static','-I',HERE/'game247','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'game247/exception_reference.cpp','-o',dll],'compile-actual-JNI-exception-boundary')
    text=checked([JDK/'java.exe','--enable-native-access=ALL-UNNAMED','-cp',str(classes)+os.pathsep+cp,'org.alilauncher.port263.FailureReference247',dll,'public-https'],'execute-real-pending-JNI-error-redaction-and-public-HTTPS')
    assert 'FAILURE247_REFERENCE_PASSED' in text and 'ALI247_PUBLIC_DISCOVERY_PASS' in text
    fixture=HERE/'game236/transaction_reference.cpp';body=fixture.read_text(encoding='utf8').split('#ifdef ALI263_REPRODUCE_235',1)[0]
    (out/'host_dirent_fixture.hpp').write_text(body,encoding='utf8');exe=out/'paths247.exe'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',out,'-I',HERE/'game247','-I',ROOT/'native/launcher-v231/core',HERE/'game247/paths_reference.cpp','-o',exe],'compile-actual-startup-path-and-no-follow-helper')
    paths=checked([exe,out/'path-fixtures'],'execute-startup-cwd-log-path-save-canary-and-symlink-rejection')
    assert 'PATHS247_REFERENCE_PASSED' in paths
    report('minecraft263-host-checks-v247.json',dict(schema=1,status='PC_actual_JNI_boundary_paths_and_public_TLS_passed_not_PS4_acceptance',directory=str(out),classes=str(classes),commands=commands,sources=[bind(p) for p in [*sources,HERE/'game247/exception_boundary.hpp',HERE/'game247/exception_reference.cpp',HERE/'game247/startup_paths.hpp',HERE/'game247/paths_reference.cpp']],typedDirentFixtureSource=bind(fixture),pendingJavaExceptionActuallyThrownThroughJni=True,productionExceptionBoundaryExecuted=True,exceptionChecks=int(re.search(r'FAILURE247_REFERENCE_PASSED checks=(\d+)',text)[1]),pathChecks=int(re.search(r'PATHS247_REFERENCE_PASSED checks=(\d+)',paths)[1]),privateMessagesPathsAndArgumentsOmitted=True,nativeSignatureCaptured=True,boundedCausesAndStacks=True,errorsRemainFailures=True,realPublicDiscoveryHttps=True,defaultCertificateValidation=True,accountOrTokenUsed=False,actualRelativeLogWrittenInSelectedDirectory=True,saveCanaryPreserved=True,symlinksAndUnknownDirectoryTypesRejected=True,physicalPs4Tested=False,code24692ExactThrowableKnown=False,titleVerified=False))
if __name__=='__main__':main()
