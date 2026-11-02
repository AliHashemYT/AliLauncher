"""AliLauncher by AliHashemYT. Real host JNI/policy and candidate invariants."""
import json,os,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-game-checks');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    classes=out/'classes'
    checked([JDK/'javac.exe','--release','25','-encoding','UTF-8','-d',classes,HERE/'game/java/LauncherAccount.java',HERE/'game/GameAccountReference.java',ROOT/'native/launcher-v231/auth/AuthLogGuard.java',ROOT/'native/launcher-v231/services/Json.java'],'compile-account-reference')
    fixture=out/'account-fixture.dll'
    checked([LLVM/'clang.exe','-std=gnu11','-shared','-static','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'game/account_fixture.c','-o',fixture],'compile-PC-only-JNI-fixture')
    text=checked([JDK/'java.exe','--enable-native-access=ALL-UNNAMED','-cp',classes,'org.ps4java.auth.GameAccountReference',fixture],'execute-capability-and-token-redaction-reference');assert 'GAME_ACCOUNT_REFERENCE_PASSED' in text
    executable=out/'input-reference.exe'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game',HERE/'game/input_reference.cpp','-o',executable],'compile-controller-policy-reference')
    text=checked([executable],'execute-controller-policy-reference');assert 'VANILLA_INPUT_REFERENCE_PASSED' in text
    transaction=out/'transaction-reference.exe'
    checked([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE/'game',HERE/'game/transaction_reference.cpp','-o',transaction],'compile-native-transaction-reference')
    text=checked([transaction,out/'fresh-transaction-fixtures'],'execute-native-transaction-reference');assert 'TRANSACTION_REFERENCE_PASSED' in text
    front=json.loads((ROOT/'artifacts/alilauncher-dev235-build-v1.json').read_text(encoding='utf8'))
    baseline=json.loads(Path(front['baseline']['path']).read_text(encoding='utf8'))
    assert front['java17SessionBodyUnchanged'] and front['accountStorageUnchanged']
    old=list(baseline['preflightInputs']);current=list(front['preflightInputs']);assert len(old)==len(current)==15
    assert [i for i in range(15) if old[i]!=current[i]]==[13]
    with zipfile.ZipFile(baseline['observerJar']['path']) as a,zipfile.ZipFile(front['observerJar']['path']) as b:
        added=set(b.namelist())-set(a.namelist());removed=set(a.namelist())-set(b.namelist())
        changed={n for n in a.namelist() if n in b.namelist() and a.read(n)!=b.read(n)}
        assert not removed and all(n.startswith(('org/ps4java/auth/LauncherAccount','org/ps4java/services/Official263Install')) for n in changed|added)
        for name in a.namelist():
            if any(x in name for x in ['AccountSession','ClientSession','ClientStorage','AuthLogGuard','LaunchIdentity']):assert a.read(name)==b.read(name),name
    game=json.loads((ROOT/'artifacts/minecraft263-game-build-v1.json').read_text(encoding='utf8'))
    main=next(r for r in game['sources'] if Path(r['path']).name=='game_main.cpp')
    text=Path(main['path']).read_text(encoding='utf8')
    assert 'while(!__atomic_load_n(&completed' in text and 'for(unsigned i=0;i<1800' not in text
    report('minecraft263-game-checks-v1.json',dict(schema=1,status='PC_checks_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,original15PreflightRowsChecked=True,onlyBridgeRowChanged=True,preservedSavedLoginClasses=True,unchangedJava17SessionBody=True,bridgeChangedClasses=sorted(changed),bridgeAddedClasses=sorted(added),physicalPS4Tested=False,titleScreenVerified=False))
if __name__=='__main__':main()
