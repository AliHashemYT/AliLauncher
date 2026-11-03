"""AliLauncher by AliHashemYT. Real JVM sink regression; injected native calls."""
import json,re
from prepare import *
def main():
    out=output('minecraft263-host244');commands=[]
    def checked(c,label):
        r=run(c,out,label,120);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text()
    classes=out/'classes'
    checked([JDK/'javac.exe','--release','25','-d',classes,HERE/'game244/StartupObserver244.java',HERE/'game244/Observer244Reference.java'],'compile-captured-output-observer-reference')
    text=checked([JDK/'java.exe','-cp',classes,'org.alilauncher.port263.Observer244Reference'],'execute-real-thread-snapshot-after-stdout-replacement');assert 'OBSERVER244_REFERENCE_PASSED' in text
    flags=sum((['-I',p] for p in includes()),[]);exe=out/'window-reference.exe'
    checked([LLVM/'clang.exe','-std=gnu11','-O2','-static',*flags,HERE/'game244/window_reference.c','-o',exe],'compile-typed-window-and-wsi-boundary-reference')
    text=checked([exe],'execute-bool-vulkan-status-and-output-forwarding');m=re.search(r'WINDOW244_REFERENCE_PASSED checks=(\d+) typedWrappers=14',text);assert m
    prior=json.loads((ROOT/'artifacts/minecraft263-host-checks-v242.json').read_text());assert prior['wrapperChecks']==44 and prior['nativeArgsReturnsAndOutputUnchanged']
    report('minecraft263-host-checks-v244.json',dict(schema=1,status='captured_output_and_typed_window_wsi_forwarding_passed_not_PS4_acceptance',directory=str(out),commands=commands,actualJvmWaitingStackCaptured=True,capturedSinkSurvivesSystemOutReplacement=True,privateThreadNamesAndSourcePathsExcluded=True,cooperativeObserverStop=True,newTypedWrappers=14,newForwardingChecks=int(m[1]),wrapperBoundaryInjected=True,previousNineWrapperChecks=44,gameDeadlineAdded=False,hangCauseConfirmed=False,physicalPs4Tested=False,titleVerified=False))
if __name__=='__main__':main()
