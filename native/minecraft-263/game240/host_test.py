"""AliLauncher by AliHashemYT. Real client query, genuine JNI, injected ICD."""
import json,os,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from loader_patch import prepare

def main():
    out=output('minecraft263-host240');commands=[]
    def checked(c,label):
        r=run(c,out,label,180);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    loader=prepare(out);command=loader['compileCommand'];includes=[]
    for i,x in enumerate(command):
        if x=='-I':includes+=['-I',command[i+1]]
    flags=['-std=gnu11','-O2','-shared','-static','-I',out,*includes,'-I',JDK.parent/'include','-I',JDK.parent/'include/win32']
    dll=out/'loader240-reference.dll';checked([LLVM/'clang.exe',*flags,loader['source']['path'],HERE/'game240/loader_reference.c','-o',dll],'compile-patched-loader-and-typed-ICD-fixture')
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'));archives=[r['file'] for r in content['files'] if r['kind'] in ['client','library']]
    prior=json.loads((ROOT/'artifacts/java25-lwjgl343-host-reference-v014.json').read_text(encoding='utf8'));natives=prior['officialPCNatives']
    for row in [*archives,*natives]:assert bind(row['path'])==row
    cp=os.pathsep.join(r['path'] for r in [*archives,*natives]);classes=out/'classes'
    checked([JDK/'javac.exe','--source','25','--target','25','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','-cp',cp,'-d',classes,HERE/'game240/VulkanLayers240Reference.java'],'compile-actual-client-query-reference')
    text=checked([JDK/'java.exe','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','--enable-native-access=ALL-UNNAMED','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe','-cp',str(classes)+os.pathsep+cp,'VulkanLayers240Reference',dll],'execute-actual-client-layer-query-original-and-patched')
    m=re.search(r'VULKAN_LAYERS240_PASSED nativeChecks=(\d+)',text);assert m
    exe=out/'notice-reference.exe';checked([LLVM/'clang++.exe','-std=c++17','-O2','-static',HERE/'game240/notice_reference.cpp','-o',exe],'compile-production-startup-notice-reference')
    text=checked([exe],'execute-zero-exit-notice-and-normal-quit-regressions');n=re.search(r'STARTUP_NOTICE240_PASSED checks=(\d+)',text);assert n
    for row in archives:assert bind(row['path'])==row
    report('minecraft263-host-checks-v240.json',dict(schema=1,status='host_actual_client_layer_query_and_startup_notice_passed_not_PS4_acceptance',directory=str(out),commands=commands,loader=loader,nativeBoundaryChecks=int(m[1]),noticeChecks=int(n[1]),actualClientPrivateLayerMethodExecuted=True,officialWindowsLwjglJniUsed=True,icdBoundaryInjected=True,originalLayerFailureReproduced=True,patchedTruthfulEmptyList=True,unsupportedRequestedLayerStillRejected=True,unknownFunctionStillNull=True,normalNativeZeroExitPreserved=True,normalPresentedQuitDoesNotShowStartupFailure=True,legacyNoticeCompatible=True,archiveHashesUnchanged=True,physicalPs4Tested=False,minecraftTitleVerified=False))
if __name__=='__main__':main()
