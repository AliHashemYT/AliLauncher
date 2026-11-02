"""Bind physical auth, Fabric failures and mod UI/service results separately."""
from common import ROOT,bind
from pathlib import Path
import json
target=ROOT/'artifacts/native-launcher-1.91-outcome-v1.json';assert not target.exists()
base=Path('H:/PS4-Java-Builds/native-launcher-console-1.91/all-20261023T111155846393Z')
jobs=Path('H:/PS4-Java-Builds/native-launcher-console-1.91/services-20261023T111219343215Z')
storage=base/'frontend/account-storage-1.91.jsonl';rows=[json.loads(l)for l in storage.read_text().splitlines()]
assert len(rows)==5 and all(x['stage']=='mount_failed'and x['code']==-2137063416 for x in rows)
auth=base/'frontend/auth-stages-1.91-156.jsonl';stages=[json.loads(l)['stage']for l in auth.read_text().splitlines()]
assert stages==['microsoft_authenticated','xbox_authenticated','xsts_authenticated','minecraft_authenticated','java_ownership_and_profile_verified']
games=[]
for run in ['1792753554277754','1792753660232703']:
 log=base/run/('v191-'+run+'-minecraft.log');text=log.read_text();exitFile=base/run/('v191-'+run+'-minecraft-exit.json');end=json.loads(exitFile.read_text())
 assert 'Loading Minecraft 1.20.1 with Fabric Loader 0.16.14'in text and'Loading 73 mods:'in text
 assert "Failed to obtain root directory for mod 'fabric-renderer-api-v1'"in text and'No file descriptors available'in text
 assert end['status']=='actual_jvm_exit_hook'and end['requestedExitCode']==-2
 games.append(dict(runId=run,log=bind(log),exit=bind(exitFile),fabricLoader='0.16.14',discoveredModCountIncludingNested=73,topLevelMods=['fabric-api','controlify','yet_another_config_lib_v3','lithium','ferritecore'],firstFatal='Fabric API resource root opening -> ZipFileSystem FileChannel open -> FileSystemException Unknown error',secondaryExplicitError='Crash report FileOutputStream open: No file descriptors available',termination='Minecraft JVM exit hook -2 after Java initialization failure',nativeFaultSignalRecorded=False,titleOrGameplayProven=False,controlifyWarning='Caught HID/JNA libjnidispatch for orbis-x86-64 missing; not the terminating exception',cwdWarning='Lithium could not create relative config parent directory'))
job=jobs/'jobs/j-6adb40b2-4';request=json.loads((job/'request.json').read_text());result=json.loads((job/'result.json').read_text())
assert request['action']=='mods.install'and request['versionId']=='YL57xq9U'and result['ok']==False and'HTTP 404'in result['error']['message']
detail=json.loads((jobs/'jobs/j-6adb40aa-2/result.json').read_text());assert detail['result']['id']==request['versionId']
result=dict(schema=1,status='physical1.91_login_and_entitlement_pass_Fabric_failure_and_mod_install_defect_captured',build=bind(ROOT/'artifacts/native-launcher-build-1.91-v2.json'),consoleArchive=bind(base/'receipt.json'),servicesArchive=bind(jobs/'receipt.json'),authStages=bind(auth),authenticatedStages=stages,automaticSavedLoginPassed=False,storageLog=bind(storage),storageErrorHex='0x809f0008',storageFailingNativeCallPreviouslyNotDisambiguated=True,games=games,modBrowser=dict(searchDetailsVersionsPhysicallyReturned=True,installPassed=False,request=bind(job/'request.json'),response=bind(job/'result.json'),cause='display projection prefers project_id over id for version rows; actual install receives project ID and requests /version/<project-id>, returning404'),changesNeeded=['Preserve working boot/runtime and licensed auth','Correct version IDs and offer search-row Install with dependency resolution','Set native game cwd/user.dir before Java/FileSystem initialization','Read/admit soft FD capacity only within existing hard limit and record stages','Distinguish SaveData module/init/user/mount results; bounded first-create retry'],originalWorldsChangedByCollection=False,rescueChanged=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
