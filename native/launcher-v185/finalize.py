from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,sys
from common import ROOT,HERE,bind
def checked(row):
 assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/native-launcher-handoff-1.85-v1.json';assert not target.exists()
 names=['native-launcher-build-1.85-v4.json','native-launcher-reference-1.85-v3.json','native-launcher-package-1.85-v2.json','native-launcher-delivery-1.85-v2.json','native-launcher-candidates-1.85-v1.json','native-launcher-lifecycle-reference-1.85-v1.json','native-launcher-nofollow-reference-1.85-v1.json']
 paths=[ROOT/'artifacts'/n for n in names];reports=[json.loads(p.read_text())for p in paths];b,r,p,d,c,life,nofollow=reports
 assert p['sourceSession']==r['build']==bind(paths[0])and d['package']==p['package']and d['transferVerified']
 assert d['buildId']==b['buildId']==p['buildId']and d['packageReadback']['sha256']==p['package']['sha256']
 assert p['sfo']['TITLE_ID']=='PSJV00004'and nofollow['physicalFilesystemValidated']is False
 out=Path('H:/PS4-Java-Builds/native-launcher-handoff-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 command=[sys.executable,str(HERE/'test_launcher_evidence.py')];result=subprocess.run(command,capture_output=True,text=True,timeout=60);log=out/'evidence-tests.log';log.write_text(result.stdout+result.stderr);assert not result.returncode
 files=set(paths)|{ROOT/'docs/native-launcher-1.85.md',log}
 # Retain local intermediate successes as well as the final candidate.
 for earlier in sorted((ROOT/'artifacts').glob('native-launcher-*1.85-*.json')):
  files.add(earlier);oldreport=json.loads(earlier.read_text())
  if oldreport.get('outputDirectory'):files.update(x for x in Path(oldreport['outputDirectory']).rglob('*')if x.is_file())
 for report in reports:
  for cmd in report.get('commands',[]):assert cmd['exitCode']==cmd.get('expectedExitCode',0);files.add(checked(cmd['log']))
  if report.get('outputDirectory'):files.update(x for x in Path(report['outputDirectory']).rglob('*')if x.is_file())
 for folder in [HERE,Path(d['packageReadback']['path']).parent]:files.update(x for x in folder.rglob('*')if x.is_file()and'__pycache__'not in x.parts)
 for row in b['sources']+b['javaSources']:files.add(checked(row))
 # Seed source is immutable archived183 data. Final delivery preserves its first full readback.
 first=checked(d['supersededDelivery']);files.add(first);prior=json.loads(first.read_text());files.add(checked(prior['packageReadback']))
 for row in d['files']:files.add(checked(row['local']))
 for reportpath in ['native-launcher-package-1.85-v1.json','native-launcher-build-1.85-v3.json','native-launcher-reference-1.85-v2.json']:
  files.add(ROOT/'artifacts'/reportpath)
 rows=[bind(x)for x in sorted(files)];index=out/'completed-output-index.json'
 index.write_text(json.dumps(dict(schema=1,files=rows,engineAncestor=bind(ROOT/'artifacts/minecraft-c1-handoff-1.84-v1.json')),indent=2)+'\n')
 result=dict(schema=1,status='phase1_native_controller_launcher_and_fresh_process_instance_handoff_delivered_physical_test_pending',title='OrbisCraft Launcher',titleId='PSJV00004',appVersion='1.85',buildId=b['buildId'],remotePath=d['remotePath'],package=p['package'],delivery=bind(paths[3]),build=bind(paths[0]),reference=bind(paths[1]),completedOutputIndex=bind(index),nativeGameEngineBaseline='physical1.83',speculative184OptimizationEnabled=False,gameplayControllerVerified=False,physicalFrontendVerified=False,physicalLoadExecLifecycleVerified=False,fabricBootIntegrated=False,modsInstalledOrVerified=[],nativeModrinthBrowserIntegrated=False,nativeMrpackInstallIntegrated=False,originalOrProgressedWorldsOverwritten=False,sharedNativeGpuAudioLanAndVMRetained=True,instanceHeapOptionsMiB=[1536,2048],largerHeapEnabled=False,evidenceTests=dict(command=command,exitCode=0,log=bind(log)),consoleTested=False,publicRedistributionReady=False,milestones=dict(phase1='native_implementation_and_PC_checks_delivered_console_pending',phase2='Fabric_loader_metadata_pinned_real_Orbis_boot_not_integrated',phase3='controller_mod_reference_exists_native_gameplay_and_mod_preset_unverified',phase4='desktop_services_reference_native_mod_browser_not_integrated',phase5='desktop_pack_validation_reference_native_mrpack_installer_not_integrated',phase6='initial_native_theme_implemented_optional_LAN_management_not_integrated'))
 target.write_text(json.dumps(result,indent=2)+'\n')
 for row in rows:
  path=Path(row['path'])
  if path.stat().st_mode&0o222:os.chmod(path,0o444)
 os.chmod(index,0o444);os.chmod(target,0o444);print(json.dumps(dict(report=str(target),remote=d['remotePath'],sha256=p['package']['sha256'],preservedFiles=len(rows))))
if __name__=='__main__':main()
