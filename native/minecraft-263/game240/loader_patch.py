"""AliLauncher by AliHashemYT. Isolated derivative of the MIT Orbis loader.

Keep the pinned upstream source/header and every existing ICD forwarder. Only
global function-pointer selection and bounded startup observations change.
"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,bind

SOURCE_SHA='a086264f9150eaffdccb20d9c3bfb277e2036b8a821877b8238264f1c2db64c3'
HEADER_SHA='f96e39ac45a882a64b2d24e1089f3410443c0922631f79a86aaac9870ad06371'
PIN='0aff500d98f1f1472c95421053de7468d6adaabc'

def prepare(out):
    game=json.loads((ROOT/'artifacts/minecraft263-game-build-v239.json').read_text(encoding='utf8'))
    old=Path(next(s for s in game['linkCommand'] if Path(s).name=='vkloader.o'))
    receipt=old.parent/'link-report.json';r=json.loads(receipt.read_text(encoding='utf8'))
    command=next(x['command'] for x in r['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-o')+1]==str(old))
    source=Path(command[command.index('-c')+1]);header=source.with_name('vkloader.h')
    assert bind(source)['sha256']==SOURCE_SHA and bind(header)['sha256']==HEADER_SHA
    text=source.read_text(encoding='utf8')
    def once(a,b):
        nonlocal text
        assert text.count(a)==1,a;text=text.replace(a,b,1)
    once('#include "vkloader.h"','#include "vkloader.h"\n/* AliLauncher integration by AliHashemYT; upstream MIT notices retained. */\nextern void ali240_vulkan_marker(int stage,int value);')
    once('  PFN_vkCreateInstance pfn = (PFN_vkCreateInstance)vk_icdGetInstanceProcAddr(NULL, "vkCreateInstance");','  ali240_vulkan_marker(3,(int)pCreateInfo->enabledLayerCount);\n  // This static integration has no layers; never silently accept one.\n  if(pCreateInfo->enabledLayerCount) {\n    ali240_vulkan_marker(4,(int)VK_ERROR_LAYER_NOT_PRESENT);\n    return VK_ERROR_LAYER_NOT_PRESENT;\n  }\n  PFN_vkCreateInstance pfn = (PFN_vkCreateInstance)vk_icdGetInstanceProcAddr(NULL, "vkCreateInstance");')
    once('  const VkResult r = pfn(pCreateInfo, pAllocator, pInstance);','  const VkResult r = pfn(pCreateInfo, pAllocator, pInstance);\n  ali240_vulkan_marker(4,(int)r);')
    once('  (void)pProperties;','  ali240_vulkan_marker(pProperties ? 2 : 1,0);\n  (void)pProperties;')
    a='  return vk_icdGetInstanceProcAddr(instance, pName);'
    b='''  // Global loader commands must return the same functions as direct calls.
  // The ICD layer enumerator rejects a non-null zero-capacity output buffer;
  // our static loader has no layers and owns the truthful empty-list contract.
  if(pName == NULL) return NULL;
  if(!strcmp(pName,"vkGetInstanceProcAddr")) return (PFN_vkVoidFunction)vkGetInstanceProcAddr;
  if(!strcmp(pName,"vkCreateInstance")) return (PFN_vkVoidFunction)vkCreateInstance;
  if(!strcmp(pName,"vkEnumerateInstanceLayerProperties")) return (PFN_vkVoidFunction)vkEnumerateInstanceLayerProperties;
  if(!strcmp(pName,"vkEnumerateInstanceExtensionProperties")) return (PFN_vkVoidFunction)vkEnumerateInstanceExtensionProperties;
  return vk_icdGetInstanceProcAddr(instance, pName);'''
    once(a,b)
    dest=out/'vkloader240.c';dest.write_text(text,encoding='utf8');(out/'vkloader.h').write_bytes(header.read_bytes())
    return dict(source=bind(dest),header=bind(out/'vkloader.h'),originalSource=bind(source),originalHeader=bind(header),baselineObject=bind(old),baselineReceipt=bind(receipt),compileCommand=command,upstreamCommit=PIN)
