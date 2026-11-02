from common import *
from prepare_target import plan
import copy
r=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'))
meta=Path(r['rawMetadata']['path']).read_bytes();m=json.loads(Path(r['rawManifest']['path']).read_text(encoding='utf8'))
target=plan(m,meta)
assert target['javaFeature']==25 and target['classFileMajor']==69 and not target['fallbackToJava17']
assert not target['launchEnabled'] and not target['downloadedGameFiles'] and target['ownershipVerificationRequiredBeforeGameDownload']
assert target['gameDirectory'].startswith('/data/ps4java/ports/minecraft-26.3/')
assert target['gameDirectory']!='/data/ps4java/launcher/v1/instances/i-bench204-fo/game'
names={x['coordinate'] for x in target['nativeIntegrations']}
for module in ['sdl','vulkan','shaderc','spvc','vma']:assert 'org.lwjgl:lwjgl-'+module+':3.4.3' in names
assert len(target['excludedDesktopNativeArtifacts'])>20
for data in [meta+b'x',meta[:-1],meta.replace(b'"26.3"',b'"26.2"',1)]:
    try:plan(m,data)
    except ValueError:pass
    else:raise AssertionError('Untrusted metadata accepted')
report('minecraft263-target-reference-v1.json',dict(schema=1,status='metadata_hash_native_dependency_and_isolation_gates_passed_PC_only',
    target=bind(ROOT/'artifacts/minecraft263-target-v1.json'),java17FallbackRejected=True,alteredMetadataRejected=True,
    desktopNativesNotMarkedAsOrbis=True,gameFilesDownloaded=False,consoleTested=False))
