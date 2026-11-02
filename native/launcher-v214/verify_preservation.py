"""Bind preserved native runtime inputs; this does not certify new PS4 behavior."""
import json
from pathlib import Path
from common import ROOT, bind

build_path=ROOT/'artifacts/native-launcher-build-2.14-v1.json'
base_path=ROOT/'artifacts/native-launcher-build-1.85-v4.json'
build=json.loads(build_path.read_text());base=json.loads(base_path.read_text())
target=ROOT/'artifacts/native-launcher-preservation-2.14-v1.json'
assert not target.exists()
preserved=[]
policy=json.loads((ROOT/'artifacts/launcher-modulepath-1.95-v1.json').read_text());vm=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert build['activeJvmArchive']==vm['activeJvmArchive'] and vm['originalArchive']==base['activeJvmArchive']==policy['bootJvmArchive'] and vm['changedArchiveMembers']==['zero-hotspot-primitives.o'];assert build['minecraftLaunchPayloads']['runtime/lib/modules']==policy['bootImage']
for key in ['audioOutArchive','crtObject']:
    assert build[key]['sha256']==base[key]['sha256'],key
    actual=bind(build[key]['path'])
    assert actual['sha256']==build[key]['sha256'] and actual['bytes']==build[key]['bytes'],key
    preserved.append(dict(component=key,file=actual))
for key in ['thread_budget','shutdown','gpu_budget','performance','telemetry','native_heap']:
    assert build['objects'][key]['sha256']==base['objects'][key]['sha256'],key
    actual=bind(build['objects'][key]['path'])
    assert actual['sha256']==build['objects'][key]['sha256'],key
    preserved.append(dict(component=key,file=actual))
libraries=[]
link=next(c['command'] for c in build['commands'] if '-pie' in c['command'])
old_link=next(c['command'] for c in base['commands'] if '-pie' in c['command'])
old_archives=[Path(s).resolve() for s in old_link if s.endswith('.a')]
new_archives=[Path(s).resolve() for s in link if s.endswith('.a')]
fs=json.loads((ROOT/'artifacts/launcher-fs-copy-1.98-v1.json').read_text());assert fs['changedArchiveMembers']==['orbis_fs.o']
gpu=json.loads((ROOT/'artifacts/launcher-gpu-va-2.02-v1.json').read_text());assert gpu['changedMembers']==['ac_orbis_drm.c.o'] and gpu['baselineObjectReproducedByteIdentically']
alignment=json.loads((ROOT/'artifacts/launcher-vm-align-2.03-v1.json').read_text());assert alignment['baselineArchive']==gpu['archive'] and alignment['originalObjectReproducedByteIdentically']
expected=[Path(alignment['archive']['path']).resolve() if a==Path(gpu['baselineArchive']['path']).resolve() else Path(vm['activeJvmArchive']['path']).resolve() if a==Path(vm['originalArchive']['path']).resolve() else Path(fs['archive']['path']).resolve() if a==Path(fs['originalArchive']['path']).resolve() else a for a in old_archives]
cachePath=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json';cache=json.loads(cachePath.read_text());assert cache['originalObjectReproducedByteIdentically'] and cache['changedMembers']==['zink_bo.c.o']
expected=[Path(cache['archive']['path']).resolve()if a==Path(cache['baselineArchive']['path']).resolve()else a for a in expected]
placementPath=ROOT/'artifacts/launcher-gpu-placement-2.09-v2.json';placement=json.loads(placementPath.read_text());assert build['gpuPlacementPolicy']==bind(placementPath) and placement['baselineArchive']==alignment['archive'] and placement['changedMembers']==['ac_orbis_drm.c.o'] and placement['originalObjectReproducedByteIdentically']
expected=[Path(placement['archive']['path']).resolve()if a==Path(placement['baselineArchive']['path']).resolve()else a for a in expected]
demandPath=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';demand=json.loads(demandPath.read_text());assert build['gpuDemandPolicy']==bind(demandPath) and demand['baselineArchive']==json.loads((ROOT/'artifacts/launcher-gpu-demand-2.13-v1.json').read_text())['archive'] and demand['changedMembers']==['ac_orbis_drm.c.o'] and demand['originalObjectReproducedByteIdentically']
expected=[Path(demand['archive']['path']).resolve()if a==Path(placement['archive']['path']).resolve()else a for a in expected]
assert new_archives==expected,'An archive other than the audited VM policy and NIO open adapter changed'
for archive in dict.fromkeys(new_archives):libraries.append(bind(archive))
assert build['objects']['io_profile']==build['objects']['launcher_io_profile']
assert build['objects']['io_profile']!=base['objects']['io_profile']
payloads=[]
for name,prior in base['minecraftLaunchPayloads'].items():
    if name in ['runtime/ps4-real-minecraft-launch.jar','runtime/lib/modules']:continue
    current=build['minecraftLaunchPayloads'][name]
    assert prior['sha256']==current['sha256'],name
    assert bind(current['path'])['sha256']==current['sha256'],name
    payloads.append(dict(packagePath=name,sha256=current['sha256']))
target.write_text(json.dumps(dict(schema=1,status='source_archive_preservation_checked_not_new_physical_pass',build=bind(build_path),baseline=bind(base_path),engineBaseline=build['gameplayEngineBaseline'],preservedComponents=preserved,gpuArchiveOnlyVaMemberChanged=True,gpuDemandPolicy=bind(demandPath),audioNetworkingArchivesIdentical=True,filesystemOpenMemberChanged=True,vmOnlyPolicyMemberChanged=True,vmPolicy=bind(ROOT/'artifacts/launcher-vm-policy-1.97-v1.json'),bootImageByteIdenticalToWorking188=True,externalModulePolicy=build['externalModules'],zinkUnusedCachePolicy=bind(cachePath),onlyGalliumZinkBoMemberChanged=True,linkedArchives=libraries,preservedPayloads=payloads,newPhysicalGameplayVerified=False),indent=2)+'\n')
print(target)
