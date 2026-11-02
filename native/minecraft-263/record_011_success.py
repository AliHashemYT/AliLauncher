"""Freeze the physically verified SDL/direct-Vulkan selected presentation test."""
from common import *
import shutil
out=output('sdl3-portcheck-011-evidence');snapshots=[]
for name in ['sdl3-orbis-library-v5.json','sdl3-orbis-present-build-v5.json','sdl3-orbis-present-package-v5.json',
    'sdl3-orbis-present-delivery-v5.json','minecraft263-console-collection-latest.json','sdl3-console-results-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
b=json.loads((out/'sdl3-orbis-present-build-v5.json').read_text(encoding='utf8'))
r=json.loads((out/'sdl3-console-results-latest.json').read_text(encoding='utf8'))
assert b['buildId']=='alilauncher-sdl3-232904b6c2b54b71'
assert r['physicalSdlVulkanPresentationPassed'] and len(r['runs'])==1 and r['runs'][0]['verified']
row=r['runs'][0];assert row['runId']=='2414445158';s=row['recordedResult']
assert s['presented']==s['video']['submitted']==s['video']['acknowledged']==718 and s['code']==0 and s['cleanup']==1
c=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[x for x in c['files'] if 'sdl-2414445158-' in x['remote']]
assert all(x['stable'] and bind(x['local']['path'])==x['local'] for x in logs)
report('sdl3-console-success-0.11.json',dict(schema=1,status='physical_PS4_SDL3_direct_Vulkan_selected_presentation_passed',
    buildId=b['buildId'],runId=row['runId'],archive=str(out),snapshots=snapshots,consoleLogs=logs,summary=s,
    userVisualConfirmation='changing backgrounds/emerald blocks appear',userHomeReturnExplicitlyReported=False,
    nativeMutexAttributePreflightPassed=True,threadAndEventChecksPassed=True,realWindowAndFlipAcknowledgments=True,
    physicalInteractiveInputTested=False,gamepadEnumerationOnly=True,
    workload='native clear/rectangle presentation diagnostic, not Minecraft or a gameplay benchmark',
    java25Executed=False,minecraftExecuted=False,java25MilestoneChanged=False))
