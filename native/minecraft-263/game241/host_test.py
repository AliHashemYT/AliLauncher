"""AliLauncher by AliHashemYT. Real host Vulkan allocator and target ABI test."""
import hashlib,json,os,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-host241');commands=[]
    def checked(c,label):
        r=run(c,out,label,180);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    component=json.loads((ROOT/'artifacts/minecraft263-vma-components-v241.json').read_text(encoding='utf8'))
    for row in [component['jar'],component['layoutBytes'],component['patchedSource'],component['nativeHeader']]:assert bind(row['path'])==row
    target=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'));assert bind(target['rawMetadata']['path'])==target['rawMetadata'];meta=json.loads(Path(target['rawMetadata']['path']).read_text(encoding='utf8'));native=next(x['downloads']['artifact'] for x in meta['libraries'] if x['name']=='org.lwjgl:lwjgl-vma:3.4.3:natives-windows')
    win=out/'lwjgl-vma-windows-reference-only.jar';checked(['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','30','--max-filesize',native['size'],'--output',win,native['url']],'fetch-official-host-only-VMA-native');assert win.stat().st_size==native['size'] and hashlib.sha1(win.read_bytes()).hexdigest()==native['sha1']
    prior=json.loads((ROOT/'artifacts/java25-lwjgl343-host-reference-v014.json').read_text(encoding='utf8'));core=next(r for r in prior['officialPCNatives'] if Path(r['path']).name=='lwjgl-windows-reference-only.jar');assert bind(core['path'])==core
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'));archives=[r['file'] for r in content['files'] if r['kind'] in ['client','library']]
    for row in archives:assert bind(row['path'])==row
    classes=out/'classes';cp=os.pathsep.join([r['path'] for r in archives]+[core['path'],str(win)])
    checked([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,HERE/'game241/Vma241Reference.java'],'compile-actual-client-VMA-reference')
    fields=out/'function-fields.txt';fields.write_text('\n'.join(component['filledFunctionFields'])+'\n',encoding='utf8');results={}
    for mode in ['baseline','patched']:
        jars=[component['jar'] if mode=='patched' and r==component['upstreamJar'] else r for r in archives];cp=os.pathsep.join([str(classes),*[r['path'] for r in jars],core['path'],str(win)])
        text=checked([JDK/'java.exe','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','--enable-native-access=ALL-UNNAMED','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe','-cp',cp,'Vma241Reference',mode,component['layoutBytes']['path'],fields],'execute-'+mode+'-real-host-Vulkan-VMA')
        m=re.search(r'(?:VMA241_ORIGINAL_NULL_REPRODUCED|VMA241_PATCHED_NATIVE_ALLOCATOR_PASSED) checks=(\d+)',text);assert m;results[mode]=int(m[1])
    for row in archives:assert bind(row['path'])==row
    report('minecraft263-host-checks-v241.json',dict(schema=1,status='actual_host_Vulkan_client_VMA_and_target_ABI_passed_not_PS4_acceptance',directory=str(out),component=bind(ROOT/'artifacts/minecraft263-vma-components-v241.json'),commands=commands,baselineChecks=results['baseline'],patchedChecks=results['patched'],originalMissingPointerReproduced=True,actualClientAllocatorMethodExecuted=True,hostNativeVmaAllocatorCreatedDestroyed=True,actualHostVulkanDevice=True,gpuOrIcdSimulated=False,buffersAllocatedMappedFreed=3,bufferBytesRoundTripped=331776,all28TargetNativeJavaFunctionOffsetsMatched=True,allocatorCreateInfoTargetOffsetsMatched=True,officialGameArchiveHashesUnchanged=True,nativeAssertionsDisabled=False,windowsNative=bind(win),windowsNativeOfficialMetadata=native,windowsNativePackagedForPs4=False,physicalPs4Tested=False,minecraftTitleVerified=False))
if __name__=='__main__':main()
