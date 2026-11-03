"""AliLauncher by AliHashemYT. Fill a genuine missing VMA function pointer.

Preserve all upstream notices and all unrelated JAR entries. The official
download cache is never modified. Native VMA/assertions are not changed.
"""
import json,os,re,sys,tarfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-vma241');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));assert bind(pin['archive']['path'])==pin['archive'];src=Path(pin['sourceDirectory'])
    java=src/'modules/lwjgl/vma/src/generated/java/org/lwjgl/util/vma/VmaVulkanFunctions.java';header=src/'modules/lwjgl/vma/src/main/c/vk_mem_alloc.h';cpp=src/'modules/lwjgl/vma/src/generated/c/org_lwjgl_util_vma_Vma.cpp'
    with tarfile.open(pin['archive']['path'],'r:gz') as archive:
        members={m.name.split('/',1)[1]:m for m in archive.getmembers() if m.isfile() and '/' in m.name}
        for p in [java,header,cpp]:assert p.read_bytes()==archive.extractfile(members[p.relative_to(src).as_posix()]).read()
    original=java.read_text(encoding='utf8');struct=header.read_text(encoding='utf8').split('typedef struct VmaVulkanFunctions',1)[1].split('} VmaVulkanFunctions;',1)[0]
    fields=list(dict.fromkeys(re.findall(r'(?:PFN_\w+|void\*)\s+VMA_NULLABLE\s+(vk\w+)\s*;',struct)));assert len(fields)==28
    helper=original.split('public VmaVulkanFunctions set(VkInstance instance, VkDevice device)',1)[1]
    filled=set(re.findall(r'\.(vk\w+)\(',helper));assert set(fields)-filled=={'vkGetPhysicalDeviceProperties2KHR'} and filled-set(fields)==set()
    anchor='            .vkGetMemoryWin32HandleKHR(dc.vkGetMemoryWin32HandleKHR);';assert original.count(anchor)==1
    text=original.replace(anchor,'            .vkGetPhysicalDeviceProperties2KHR(ic.vkGetPhysicalDeviceProperties2 != NULL ? ic.vkGetPhysicalDeviceProperties2 : ic.vkGetPhysicalDeviceProperties2KHR)\n'+anchor,1)
    text=text.replace('public class VmaVulkanFunctions','/* AliLauncher integration by AliHashemYT: fill the genuine core/KHR properties2 pointer. */\npublic class VmaVulkanFunctions',1)
    assert set(re.findall(r'\.(vk\w+)\(',text.split('public VmaVulkanFunctions set(VkInstance instance, VkDevice device)',1)[1]))==set(fields)
    altered=out/java.name;altered.write_text(text,encoding='utf8');classes=out/'classes'
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'));base=next(r['file'] for r in content['files'] if r['kind']=='library' and Path(r['file']['path']).name=='lwjgl-vma-3.4.3.jar');assert bind(base['path'])==base
    javaJars=[r['file'] for r in content['files'] if r['kind']=='library' and Path(r['file']['path']).name in ['lwjgl-3.4.3.jar','lwjgl-vulkan-3.4.3.jar']]
    annotation=ROOT/'.deps/jspecify-1.0.0.jar';cp=os.pathsep.join([base['path'],*[r['path'] for r in javaJars],str(annotation)])
    checked([JDK/'javac.exe','--release','8','-encoding','UTF-8','-implicit:none','-cp',cp,'-d',classes,altered],'compile-genuine-VMA-helper-with-properties2')
    with zipfile.ZipFile(base['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    assert not any(n.upper().startswith('META-INF/') and n.upper().endswith(('.RSA','.SF','.DSA','.EC')) for n in entries),'Signed upstream archive requires separate signature review'
    changed=[]
    for p in classes.rglob('*.class'):
        n=p.relative_to(classes).as_posix();assert n in entries and n.startswith('org/lwjgl/util/vma/VmaVulkanFunctions');assert int.from_bytes(p.read_bytes()[6:8],'big')==52
        if entries[n]!=p.read_bytes():changed.append(n);entries[n]=p.read_bytes()
    assert 'org/lwjgl/util/vma/VmaVulkanFunctions.class' in changed
    jar=out/'lwjgl-vma-orbis-game-3.4.3.jar'
    with zipfile.ZipFile(jar,'x',zipfile.ZIP_DEFLATED) as z:
        for n,data in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(base['path']) as a,zipfile.ZipFile(jar) as b:
        assert set(a.namelist())-set(b.namelist()) <= {n for n in a.namelist() if n.endswith('/')}
        assert {n for n in b.namelist() if a.read(n)!=b.read(n)}==set(changed)
    # Compile the exact target native-header layout with its original VMA
    # configuration, without implementation or any executable test substitute.
    native=json.loads((ROOT/'artifacts/minecraft263-native-modules-v1.json').read_text(encoding='utf8'))
    command=list(next(r['command'] for r in native['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==cpp.name))
    prefix=cpp.read_text(encoding='utf8').split('#include "vk_mem_alloc.h"',1)[0].replace('#define VMA_IMPLEMENTATION','/* layout only; implementation remains in the frozen native archive */')
    values=['sizeof(VmaVulkanFunctions)','alignof(VmaVulkanFunctions)',*['offsetof(VmaVulkanFunctions,'+n+')' for n in fields],'sizeof(VmaAllocatorCreateInfo)','alignof(VmaAllocatorCreateInfo)',*['offsetof(VmaAllocatorCreateInfo,'+n+')' for n in ['instance','device','physicalDevice','pVulkanFunctions','vulkanApiVersion']]]
    layoutSource=out/'vma-layout241.cpp';layoutSource.write_text(prefix+'#include "vk_mem_alloc.h"\n#include <stddef.h>\n#include <stdint.h>\nextern "C" __attribute__((section(".ali241_layout"),used)) const uint64_t ali241_layout[]={'+','.join(values)+'};\n',encoding='utf8')
    obj=out/'vma-layout241.o';command[command.index('-c')+1]=str(layoutSource);command[command.index('-o')+1]=str(obj);checked(command,'compile-actual-Orbis-VMA-structure-layout')
    raw=out/'vma-layout241.bin';checked([LLVM/'llvm-objcopy.exe','--dump-section','.ali241_layout='+str(raw),obj],'extract-target-VMA-layout-only')
    assert len(raw.read_bytes())==len(values)*8;layout=[int.from_bytes(raw.read_bytes()[i:i+8],'little') for i in range(0,len(raw.read_bytes()),8)]
    assert layout[:2]==[224,8] and layout[2:30]==list(range(0,224,8))
    report('minecraft263-vma-components-v241.json',dict(schema=1,status='VMA_helper_and_target_ABI_built_not_PS4_verified',directory=str(out),sourceCommit=pin['commit'],jar=bind(jar),upstreamJar=base,originalSource=bind(java),patchedSource=bind(altered),nativeHeader=bind(header),originalNativeSource=bind(cpp),changedJarEntries=sorted(changed),allOtherJarEntriesUnchanged=True,filledFunctionFields=fields,formerMissingFunction='vkGetPhysicalDeviceProperties2KHR',layout=layout,layoutObject=bind(obj),layoutBytes=bind(raw),layoutSource=bind(layoutSource),targetFunctionsStructBytes=layout[0],targetFunctionsStructFields=28,nativeVmaArchiveUnchanged=True,assertionsDisabled=False,commands=commands,physicalPs4Tested=False))
if __name__=='__main__':main()
