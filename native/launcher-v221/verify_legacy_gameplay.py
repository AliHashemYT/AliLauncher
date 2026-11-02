"""Bind physical217 and original189 race/VBO/save evidence to the exact new candidate."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re
bp=ROOT/'artifacts/native-launcher-build-2.21-v2.json';build=json.loads(bp.read_text());classes=Path(build['outputDirectory'])/'classes'
out=Path('G:/OrbisCraft-Builds/legacy189-gameplay-reference-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
policy=json.loads(Path(build['legacyPolicy']['path']).read_text());seed=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());cp=os.pathsep.join([str(classes),*[r['path']for k,r in policy['payloads'].items()if k.endswith('-backend.jar')],*[str(p)for p in(Path(seed['packageRoot'])/'runtime/fabric').glob('*.jar')]])
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);print(label+' passed',flush=True);return r.stdout
ref=ROOT/'native/legacy-runtime-v221/reference/LegacySettingsReference.java'
run([jdk/'javac.exe','-cp',classes,'-d',out/'classes',ref],'compile-options-migration-reference')
text=run([jdk/'java.exe','-Xverify:all','-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.legacy.reference.LegacySettingsReference',out/'synthetic-instances'],'actual-final-migration-backups-world-isolation')
assert 'LEGACY_SETTINGS_PASS'in text
failureProof=json.loads((ROOT/'artifacts/launcher-legacy-failure-reference-2.21-v1.json').read_text());assert failureProof['vanillaTransformationByteIdentical'] and failureProof['build']==bind(bp)
hostPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T141212106672Z/receipt.json');host=json.loads(hostPath.read_text());racePath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261025T103439717016Z/receipt.json');race=json.loads(racePath.read_text());oldPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261025T090431450064Z/receipt.json');old=json.loads(oldPath.read_text())
for d in [host,race,old]:assert bind(d['log']['path'])==d['log']
hostLog=Path(host['log']['path']).read_text(errors='replace');raceLog=Path(race['log']['path']).read_text(errors='replace');oldLog=Path(old['log']['path']).read_text(errors='replace')
assert host['actualMenuStableAndNormalQuit'] and host['exitCode']==0 and host['worldTested'] and host['officialDemoArgument'] and not host['physicalPS4Verified']
assert race['shutdownRaceForced'] and race['actualMenuStableAndNormalQuit'] and 'orphan_stop_task_after_server_termination completing_original_task'in raceLog
assert old['oldStopWait'] and old['shutdownRaceForced'] and old['timedOut'] and not old['actualMenuStableAndNormalQuit'] and 'SERVER_SAVED_AND_STOPPED_BEFORE_ENQUEUE'in oldLog and 'Futures.getUnchecked'in oldLog
for t in [hostLog,raceLog]:
 assert t.count('SAVE_QUIT_RETURNED entries=')==2 and 'TWO_WORLD_ENTRIES_SAVE_QUIT_PASS'in t and 'SoundSystem shutting down'in t
 assert 'NATIVE1080_AND_F8_MINECRAFT_RESIZE_PASS' in t
 uploads=re.findall(r'vboUploadCount=(\d+)',t);assert uploads and max(map(int,uploads))>0
 assert re.findall(r'WORLD_FIXTURE GL_ERROR (\d+)',t)==['0','0']
# Exact sparse-image build classes were first in the normal host run. Validate
# the retained input path as well as source/bytecode bindings; race-only seam never ships.
for row in build['javaSources']:assert bind(row['path'])==row
finalSources=[]
for name in ['LegacyLoader.java','LegacyRepairs.java','LegacyShutdown.java','LegacyTrace.java']:
 actual=next(Path(r['path'])for r in build['javaSources']if Path(r['path']).name==name)
 snapshot=next(Path(r['path'])for r in host['sources']if Path(r['path']).name==name)
 assert actual.read_text()==snapshot.read_text();finalSources.append(bind(actual))
script=ROOT/'native/legacy-runtime-v221/reference/run_world.py';assert 'parent.insert(1 if args.startup_failure else 0,args.built_classes)'in script.read_text()
result=dict(schema=1,status='PC_original189_world_VBO_save_reopen_exit_and_reproduced_stop_race_guard_pass',build=bind(bp),physical217=bind(ROOT/'artifacts/native-launcher-2.17-outcome-v1.json'),normalOriginalWorld=bind(hostPath),fixedForcedRace=bind(racePath),oldForcedRace=bind(oldPath),originalStopRaceReproduced=True,originalStopTaskCompletedOnlyAfterServerTerminated=True,worldSavedReopenedTwice=True,actualVboUploadsObserved=True,hostGlErrors=[0,0],optionsOnlyMigrationBackupsAndWorldPreservation=True,commands=commands,finalSources=finalSources,finalClasses=[bind(p)for p in sorted((classes/'org/ps4java/legacy').glob('*.class'))],settingsFixture=bind(ref),hostReferenceDriver='NVIDIA RTX2070SUPER; OpenAL null',physicalGeometryFixed=False,physicalSaveQuitFixed=False,physicalSpeedupMeasured=False,source=bind(__file__),outputDirectory=str(out))
target=ROOT/'artifacts/launcher-legacy-gameplay-2.21-v2.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
