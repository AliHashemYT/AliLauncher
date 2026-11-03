"""AliLauncher by AliHashemYT. Reproduce2.35, check isolated2.36 and preservation."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source-only',action='store_true');args=parser.parse_args()
    out=output('minecraft263-game236-checks');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    for old in [True,False]:
        exe=out/('reproduce235.exe' if old else 'transaction236.exe')
        c=[LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game236','-I',ROOT/'native/launcher-v231/core']
        if old:c+=['-DALI263_REPRODUCE_235']
        checked(c+[HERE/'game236/transaction_reference.cpp','-o',exe],'compile-'+exe.stem)
        text=checked([exe,out/('fixtures235' if old else 'fixtures236')],'execute-'+exe.stem)
        assert ('REPRODUCED235_NATIVE_LSTAT_GATE checks=11' if old else 'TRANSACTION236_REFERENCE_PASSED checks=113 rawLstatCalls=0') in text
    # The production account classes and input policy have not changed. Run
    # their existing real host references, rather than replacing them with mocks.
    classes=out/'classes'
    checked([JDK/'javac.exe','--release','25','-encoding','UTF-8','-d',classes,HERE/'game/java/LauncherAccount.java',HERE/'game/GameAccountReference.java',ROOT/'native/launcher-v231/auth/AuthLogGuard.java',ROOT/'native/launcher-v231/services/Json.java'],'compile-account-reference')
    fixture=out/'account-fixture.dll'
    checked([LLVM/'clang.exe','-std=gnu11','-shared','-static','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'game/account_fixture.c','-o',fixture],'compile-host-JNI-fixture')
    assert 'GAME_ACCOUNT_REFERENCE_PASSED' in checked([JDK/'java.exe','--enable-native-access=ALL-UNNAMED','-cp',classes,'org.ps4java.auth.GameAccountReference',fixture],'execute-account-capability-and-redaction')
    exe=out/'input-reference.exe'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game',HERE/'game/input_reference.cpp','-o',exe],'compile-controller-policy-reference')
    assert 'VANILLA_INPUT_REFERENCE_PASSED' in checked([exe],'execute-controller-policy-reference')
    result=dict(schema=1,status='PC_source_checks_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,reproduced235Error22=True,transactionChecks=113,typedSymlinkAndUnknownEntryRejection=True,realNoFollowHelperExecuted=True,rawLstatNotAliasedToStat=True,physicalPS4Tested=False,titleScreenVerified=False)
    if not args.source_only:
        oldFront=json.loads((ROOT/'artifacts/alilauncher-dev235-build-v1.json').read_text(encoding='utf8'))
        oldGame=json.loads((ROOT/'artifacts/minecraft263-game-build-v1.json').read_text(encoding='utf8'))
        front=json.loads((ROOT/'artifacts/alilauncher-dev236-build-v1.json').read_text(encoding='utf8'))
        game=json.loads((ROOT/'artifacts/minecraft263-game-build-v236.json').read_text(encoding='utf8'))
        for b in [front,game]:
            for row in [b['executable'],*b['sources']]:assert bind(row['path'])==row
        assert front['preflightInputs']==oldFront['preflightInputs'] and len(front['preflightInputs'])==15
        assert front['observerJar']==oldFront['observerJar']
        assert game['preflight']==oldGame['preflight'] and game['image']==oldGame['image'] and game['packaged']==oldGame['packaged']
        oldObjects={Path(r['path']).name:r for r in oldGame['objects']}
        changed={Path(r['path']).name for r in game['objects'] if r!=oldObjects[Path(r['path']).name]}
        assert changed=={'game-main.o','transaction.o','handoff.o'}
        assert {k for k in front['objects'] if front['objects'][k]!=oldFront['objects'][k]}=={'launcher_platform','launcher_auth_handoff'}
        transaction=next(r for r in game['objects'] if Path(r['path']).name=='transaction.o')
        symbols=checked([LLVM/'llvm-nm.exe','--undefined-only',transaction['path']],'verify-native-transaction-imports')
        assert 'lstat' not in symbols and all(s in symbols for s in ['opendir','readdir','closedir','stat'])
        main=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game_main.cpp')).read_text(encoding='utf8')
        assert 'experimental-instance-validation-phase' in main and 'if(!release){int c=orbiscraft_handoff_exec()' not in main
        assert 'while(!__atomic_load_n(&completed' in main and 'for(unsigned i=0;i<1800' not in main
        platform=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name=='launcher_platform.cpp')).read_text(encoding='utf8')
        assert platform.index('if(orbiscraft_frontend_only())')<platform.index('if(lc_init(&store,ROOT))')
        result.update(status='PC_checks_passed_not_PS4_acceptance',all15PreflightInputsUnchanged=True,observerJarUnchanged=True,java25ImageAndProvidersUnchanged=True,java17GameSessionUnchanged=True,transactionNativeLstatImportAbsent=True,frontendOnlyFlagStopsAutomaticGameTicketProcessing=True,frontendBuild=bind(ROOT/'artifacts/alilauncher-dev236-build-v1.json'),gameBuild=bind(ROOT/'artifacts/minecraft263-game-build-v236.json'))
    report('minecraft263-game236-source-checks-v1.json' if args.source_only else 'minecraft263-game-checks-v236.json',result)
if __name__=='__main__':main()
