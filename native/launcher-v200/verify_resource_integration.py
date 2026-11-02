from common import ROOT,HERE,bind
from pathlib import Path
import json
bp=ROOT/'artifacts/native-launcher-build-2.00-v4.json';b=json.loads(bp.read_text());poolPath=ROOT/'artifacts/fabric-resource-pool-1.94-v1.json';p=json.loads(poolPath.read_text());out=Path(b['outputDirectory']);t=(out/'zero_bootstrap_gpu.cpp').read_text()
assert '!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=jdk.zipfs=/app0/runtime/ps4-zipfs-pool-classes":"-Dps4java.zipfs.pool.enabled=false"'in t
for path,row in p['payloads'].items():
 assert b['minecraftLaunchPayloads'][path]==row and bind(row['path'])==row
 assert 'check_file("/app0/'+path+'",'+str(row['bytes'])+',"'+row['sha256']+'"'in t
assert 'orbiscraft_selected_fabric(void){return !strcmp(selected.loader,"fabric");}'in(HERE/'core/platform.cpp').read_text()
old=json.loads((ROOT/'artifacts/native-launcher-build-1.93-v2.json').read_text());vm=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert vm['originalArchive']==old['activeJvmArchive'] and vm['activeJvmArchive']==b['activeJvmArchive'] and old['minecraftLaunchPayloads']['runtime/lib/modules']==b['minecraftLaunchPayloads']['runtime/lib/modules']
# All actual upstream mod files, config and dependency binaries retain their bytes.
retained=[]
for row in json.loads((ROOT/'artifacts/native-fabric-seed-1.87-v3.json').read_text())['files']:
 path=row['packagePath']
 if 'fabric-loader-0.16.14-orbis.1.jar'in path:continue
 assert b['minecraftLaunchPayloads'][path]['sha256']==row['sha256'],path;retained.append(path)
assert 'runtime/fabric/fabric-loader-0.16.14-orbis.1.jar'not in b['minecraftLaunchPayloads']
assert b['minecraftLaunchPayloads']['runtime/fabric/fabric-loader-0.16.14-orbis.2.jar']==p['patchedLoader']
combined=json.loads((ROOT/'artifacts/native-fabric-combined-reference-2.00-v6.json').read_text());assert combined['finalBuild']==bind(bp) and combined['finalCompiledClassesFirstOnClasspath']
assert 'FABRIC_RESOURCE_ROOTS_PASS roots=74 metadataReads=72' in ''.join(Path(c['log']['path']).read_text(errors='replace')for c in combined['commands'])
target=ROOT/'artifacts/fabric-resource-integration-2.00-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='Fabric_only_gate_and_final_payload_integrity_bound_PC',build=bind(bp),pool=bind(poolPath),combined=bind(ROOT/'artifacts/native-fabric-combined-reference-2.00-v6.json'),retainedModDependencyAndConfigPayloads=retained,originalImageByteIdentical=True,vmOnlyPolicyMemberChanged=True,authFrontendVanillaZipfsUnpatched=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
