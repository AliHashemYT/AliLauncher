"""Retain the complete1.49 gate and verify the separate module-load delta."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[2]
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
old=ROOT/'native/gpu/window-delivery-v149/network_gates.py'
text=old.read_text().replace('1.49','1.50').replace('v149','v150').replace('1.48','1.49').replace('v148','v149')
text=text.replace('network-prerequisites-reference-v2','network-prerequisites-reference-v3')
text=once(text,"{'javaStage':'Java DNS invoke'}","{'javaStage':'Native SceNet initialization begin'}")
text=once(text,"len(ref['cases'])==19","len(ref['cases'])==21 and ref['nonzeroModulePreventsNetAndDns'] and ref['moduleId']==0x8000001c")
text=once(text,"delta['newFirmwareApis']==['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy']","delta['newFirmwareApis']==['sceSysmoduleLoadModuleInternal'] and delta['newUndefinedImports']==[] and delta['moduleId']==0x8000001c and not delta['nonzeroModuleCodeAccepted']")
start=text.index("    normal=artifact('network-setup-source-normalization-v2.json')")
end=text.index("    grammar=artifact(",start)
text=text[:start]+"    require(delta['randomDeviceUnchanged'] and ref['randomDeviceSource']['sha256']==binding(ROOT/'native/network-prerequisites-v2/random_device.hpp')['sha256'],'Random device bytes changed')\n"+text[end:]
text=once(text,"grammar['checks']==248","grammar['checks']==273")
text=text.replace('passed_actual_scenet_setup_import_and_call_retention','passed_actual_scenet_module_setup_call_retention')
text=once(text,"final['newUndefinedImports']==['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy']","final['newUndefinedImports']==[] and final['retainedSetupCallCounts']['sceSysmoduleLoadModuleInternal']>=1")
target=ROOT/'native/gpu/window-delivery-v150/network_gates.py';assert not target.exists();ast.parse(text);target.write_text(text)
print('Prepared1.50 gate retaining the actual1.49 gate and273 malformed-component checks.')
