from common import ROOT,HERE,bind
from pathlib import Path
import json,re

target=ROOT/'artifacts/launcher-boot-integration-2.25-v4.json';assert not target.exists()
buildPath=ROOT/'artifacts/native-launcher-build-2.25-v4.json';b=json.loads(buildPath.read_text())
policyPath=ROOT/'artifacts/launcher-modulepath-1.95-v1.json';p=json.loads(policyPath.read_text());out=Path(b['outputDirectory'])
baseline=json.loads((ROOT/'artifacts/native-launcher-build-1.88-v4.json').read_text())
vm=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert b['activeJvmArchive']==vm['activeJvmArchive'] and b['primitivesSource']==vm['primitivesSource']
assert vm['originalArchive']==baseline['activeJvmArchive']==p['bootJvmArchive'] and vm['changedArchiveMembers']==['zero-hotspot-primitives.o']
assert b['minecraftLaunchPayloads']['runtime/lib/modules']==p['bootImage']
header=(out/'zero_probe_inputs.h').read_text();native=Path(b['primitivesSource']['path']).read_text()
assert '#define PS4JAVA_ZERO_IMAGE_BYTES '+str(p['bootImage']['bytes'])+'ULL' in header
assert p['bootImage']['sha256']in header
assert 'pinned_image_bytes = '+str(p['bootImage']['bytes'])+'ULL'in native
bootstrap=(out/'zero_bootstrap_gpu.cpp').read_text()
assert bootstrap.count('--module-path=/app0/runtime/launcher-modules')==1
assert 'ps4java_dns_configure("192.168.1.1",nullptr,stage)' in bootstrap and '192.178.' not in bootstrap
assert "ftp.connect('192.168.1.15',2121)" in (HERE/'deliver.py').read_text()
assert '--upgrade-module-path'not in bootstrap
assert 'orbiscraft_files_prepare()'in bootstrap and 'orbiscraft_files_register(env)'in bootstrap
assert 'getcwd(' not in bootstrap and 'chdir(' not in bootstrap and '{cwd_option,nullptr}'in bootstrap
assert 'orbiscraft_java_directory()' in bootstrap and '-Dsun.nio.fs.chdirAllowed=true' in bootstrap
assert 'game_directory_policy_failed'in (HERE/'core/platform.cpp').read_text()
assert 'chdir(' not in (HERE/'core/platform.cpp').read_text()
assert bootstrap.index('External source module and loader-policy SHA256')<bootstrap.index('r->create_code=JNI_CreateJavaVM')
for path,row in p['payloads'].items():
 assert b['minecraftLaunchPayloads'][path]==row and bind(row['path'])==row
 assert 'check_file("/app0/'+path+'",'+str(row['bytes'])+',"'+row['sha256']+'"'in bootstrap
link=next(c['command']for c in b['commands']if '-pie'in c['command'])
assert link.count(vm['activeJvmArchive']['path'])==1 and p['bootJvmArchive']['path']not in link and not any('image190.a'in s for s in link)
service=(HERE/'core/services.cpp').read_text();body=service[service.index('static void* serviceThread'):service.index('int lc_services_startup')]
assert body.index('ps4java_gpu_fault_install')<body.index('ps4jvm_zero_bootstrap_probe')
assert 'anchor=serviceThread' in body and 'O_EXCL' in body
collector=(HERE/'collect.py').read_text()
producer=re.search(r"m=re.fullmatch\(r'([^']+)'",collector)[1]
for version in ['v200','v201','v202','v203','v204','v205','v206','v207','v208','v211','v225']:assert re.fullmatch(producer,version+'-1792819999999999-minecraft.log')
assert not re.fullmatch(producer,'account-vault.json') and not re.fullmatch(producer,'tokens.json')
front=re.search(r"re.fullmatch\(r'([^']*handoff[^']+)'",collector)[1]
assert re.fullmatch(front,'handoff-2.09-1792819999-42.jsonl') and re.fullmatch(front,'auth-stages-2.25-42.jsonl') and not re.fullmatch(front,'account.vault')

old=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
assert p['bootModules']==old['bootstrapModules']
assert p['platformModules']==old['platformModules']+['java.transaction.xa','java.sql','java.security.sasl','java.naming','jdk.naming.dns','java.compiler','java.net.http']
for row in [p['loaderPolicyPinnedSource'],p['loaderPolicySource'],p['loaderPolicyClass']]:assert bind(row['path'])==row
source=Path(p['loaderPolicySource']['path']).read_text();original=Path(p['loaderPolicyPinnedSource']['path']).read_text()
for marker,names in [('@@BOOT_MODULE_NAMES@@',p['bootModules']),('@@PLATFORM_MODULE_NAMES@@',p['platformModules'])]:original=original.replace(marker,'", "'.join(names))
assert original==source
result=dict(schema=1,status='final_native_boot_module_inputs_and_fault_capture_bound_PC',build=bind(buildPath),modulePolicy=bind(policyPath),moduleExecutionReference=bind(ROOT/'artifacts/launcher-modulepath-reference-1.95-v1.json'),workingImageBytePreserved=True,vmOnlyPolicyMemberChanged=True,vmPolicy=bind(ROOT/'artifacts/launcher-vm-policy-1.97-v1.json'),addedModuleHashesCheckedBeforeVm=True,existingBootModuleAssignmentsUnchanged=True,externalApiModulesAssignedPlatformLoader=True,frontendFaultCaptureBeforeVm=True,accountRuntimeFeatureClaims=False,physicalPs4Verified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
