"""Bind preserved native runtime inputs; this does not certify new PS4 behavior."""
import json
from pathlib import Path
from common import ROOT, bind

build_path=ROOT/'artifacts/native-launcher-build-1.92-v5.json'
base_path=ROOT/'artifacts/native-launcher-build-1.85-v4.json'
build=json.loads(build_path.read_text());base=json.loads(base_path.read_text())
target=ROOT/'artifacts/native-launcher-preservation-1.92-v2.json'
assert not target.exists()
preserved=[]
policy=json.loads((ROOT/'artifacts/launcher-modulepath-1.91-v2.json').read_text());assert build['activeJvmArchive']==base['activeJvmArchive']==policy['bootJvmArchive'];assert build['minecraftLaunchPayloads']['runtime/lib/modules']==policy['bootImage']
for key in ['audioOutArchive','crtObject']:
    assert build[key]['sha256']==base[key]['sha256'],key
    actual=bind(build[key]['path'])
    assert actual['sha256']==build[key]['sha256'] and actual['bytes']==build[key]['bytes'],key
    preserved.append(dict(component=key,file=actual))
for key in ['thread_budget','shutdown','gpu_budget','performance','telemetry','native_heap','io_profile']:
    assert build['objects'][key]['sha256']==base['objects'][key]['sha256'],key
    actual=bind(build['objects'][key]['path'])
    assert actual['sha256']==build['objects'][key]['sha256'],key
    preserved.append(dict(component=key,file=actual))
libraries=[]
link=next(c['command'] for c in build['commands'] if '-pie' in c['command'])
old_link=next(c['command'] for c in base['commands'] if '-pie' in c['command'])
old_archives=[Path(s).resolve() for s in old_link if s.endswith('.a')]
new_archives=[Path(s).resolve() for s in link if s.endswith('.a')]
assert new_archives==old_archives,'Native engine archive path changed'
for archive in dict.fromkeys(new_archives):libraries.append(bind(archive))
payloads=[]
for name,prior in base['minecraftLaunchPayloads'].items():
    if name in ['runtime/ps4-real-minecraft-launch.jar','runtime/lib/modules']:continue
    current=build['minecraftLaunchPayloads'][name]
    assert prior['sha256']==current['sha256'],name
    assert bind(current['path'])['sha256']==current['sha256'],name
    payloads.append(dict(packagePath=name,sha256=current['sha256']))
target.write_text(json.dumps(dict(schema=1,status='source_archive_preservation_checked_not_new_physical_pass',build=bind(build_path),baseline=bind(base_path),engineBaseline=build['gameplayEngineBaseline'],preservedComponents=preserved,identicalLinkedArchivePaths=True,bootImageAndJvmByteIdenticalToWorking188=True,externalModulePolicy=build['externalModules'],linkedArchives=libraries,preservedPayloads=payloads,newPhysicalGameplayVerified=False),indent=2)+'\n')
print(target)
