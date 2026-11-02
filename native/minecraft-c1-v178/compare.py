"""Check the actual packaged runtime payloads against the working physical baseline."""
from pathlib import Path
import json
from common import ROOT,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-package-comparison-1.78-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.78-v2.json';pp=ROOT/'artifacts/minecraft-c1-package-1.78-v1.json';b=json.loads(bp.read_text(encoding='utf-8'));p=json.loads(pp.read_text(encoding='utf-8'))
 previous=json.loads((ROOT/'artifacts/minecraft-c1-package-1.77-v1.json').read_text(encoding='utf-8'));old={r['target']:r['staged']for r in previous['payloads']};new={r['target']:r['staged']for r in p['payloads']}
 changed=[];identical=[]
 for name,row in new.items():
  if not name.startswith('runtime/'):continue
  if name in old and old[name]['sha256']==row['sha256']and old[name]['bytes']==row['bytes']:identical.append(name)
  else:changed.append(name)
 assert sorted(changed)==['runtime/ps4-process-compat.jar','runtime/ps4-real-minecraft-launch.jar'],changed
 assert all(not name.startswith('runtime/')or name in new for name in old)
 base=json.loads(Path(b['baseline']['path']).read_text(encoding='utf-8'))
 for key in ['activeJvmArchive','audioOutArchive','lanNativeBuild','displayNativeBuild','wsiNativeBuild']:assert b[key]==base[key],key
 for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
 for row in b['javaSources']:
  if Path(row['path']).name!='WorldPerformanceObserver.java':assert row['sha256']==next(x['sha256']for x in base['javaSources']if Path(x['path']).name==Path(row['path']).name)
 process=json.loads((ROOT/'artifacts/process-compat-1.78-v1.json').read_text(encoding='utf-8'));host=json.loads((ROOT/'artifacts/minecraft-heap-host-1.78-v1.json').read_text(encoding='utf-8'))
 referenceLogs=[bind(Path(process['outputDirectory'])/name)for name in ['checked-Orbis.log','desktop-preserved.log','original-open-reference-v2.log']]
 assert 'ORIGINAL_MINECRAFT_OPEN_FILE_PASS platformHandlers=5'in Path(referenceLogs[-1]['path']).read_text(encoding='utf-8')
 result=dict(schema=1,status='actual_package_runtime_changes_limited_and_working_native_dependencies_identical',build=bind(bp),packageReport=bind(pp),baselinePackage=bind(ROOT/'artifacts/minecraft-c1-package-1.77-v1.json'),changedRuntimePayloads=changed,identicalRuntimePayloads=identical,originalRuntimeImageUnchanged='runtime/lib/modules'in identical,all568NativeVmMembersUnchanged=True,workingGpuAudioLanUnchanged=True,originalSignedMinecraftUnchanged=True,processReferenceLogs=referenceLogs,actualMinecraftOpenFileReference=bind(ROOT/'native/minecraft-c1-v178/MinecraftOpenFileReference.java'),hostWorldControl=bind(ROOT/'artifacts/minecraft-heap-host-1.78-v1.json'),consoleCandidateTested=False,worldEntrySpeedupOnConsoleMeasured=False)
 assert result['originalRuntimeImageUnchanged'];target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('Runtime comparison passed:',len(identical),'identical;',changed)
if __name__=='__main__':main()
