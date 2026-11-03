"""AliLauncher by AliHashemYT. Real JVM dumps; injected C forwarding checks."""
import json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from prepare import includes
def main():
    out=output('minecraft263-host242');commands=[]
    def checked(c,label):
        r=run(c,out,label,120);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    classes=out/'classes';checked([JDK/'javac.exe','--release','25','-d',classes,HERE/'game242/StartupObserver242.java',HERE/'game242/Observer242Reference.java'],'compile-real-JVM-observer-reference')
    text=checked([JDK/'java.exe','-cp',classes,'org.alilauncher.port263.Observer242Reference'],'execute-real-JVM-thread-snapshot-and-cooperative-stop');assert 'OBSERVER242_REFERENCE_PASSED' in text
    exe=out/'boundary-reference.exe';flags=['-I',JDK.parent/'include','-I',JDK.parent/'include/win32']
    for p in includes():flags+=['-I',p]
    checked([LLVM/'clang.exe','-std=gnu11','-O2','-static',*flags,HERE/'game242/boundary_reference.c','-o',exe],'compile-typed-native-boundary-reference')
    text=checked([exe],'execute-argument-return-and-output-forwarding');m=re.search(r'BOUNDARY242_REFERENCE_PASSED checks=(\d+) typedWrappers=9',text);assert m
    report('minecraft263-host-checks-v242.json',dict(schema=1,status='host_observer_and_typed_forwarding_passed_not_hang_fix_or_PS4_acceptance',directory=str(out),commands=commands,actualJvmThreadDumpExecuted=True,waitingThreadObserved=True,threadNamesAndSourcePathsExcluded=True,cooperativeObserverStop=True,gameDeadlineAdded=False,wrapperCount=9,wrapperChecks=int(m[1]),wrapperBoundaryInjected=True,nativeArgsReturnsAndOutputUnchanged=True,shaderTextAndFileNamesNotLogged=True,physicalPs4Tested=False,hangCauseConfirmed=False,minecraftTitleVerified=False))
if __name__=='__main__':main()
