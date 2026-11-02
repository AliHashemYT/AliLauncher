from common import ROOT,bind
from pathlib import Path
import json

base=Path('H:/PS4-Java-Builds/native-launcher-console-1.99/all-20261023T183407294781Z')
selection=Path('H:/PS4-Java-Builds/native-launcher-console-1.99/selection-20261023T183554520811Z/receipt.json')
run='1792780177321166';log=base/run/f'v199-{run}-minecraft.log';text=log.read_text()
state=json.loads(selection.read_text());assert state['selection']['safe']=='1' and state['installedJarCount']==49 and state['controlifyJar']=='Controlify-1.6.0+1.20.jar'
line=next(line for line in text.splitlines()if line.startswith('ORBIS_FABRIC_INITIALIZED '));mods=json.loads(line.split(' ',1)[1])['mods'].split(',')
assert mods==['fabricloader@0.16.14','java@17','minecraft@1.20.1','mixinextras@0.4.1']
assert 'actual_title_screen_stable_no_loading_overlay' in text and 'ORBIS_ARCHIVE_POOL retained=8 peak=8 limit=8 poisoned=0' in text
assert 'ownershipVerified=true' in text and 'actualGameMethodCompiledByC1":true' in text
target=ROOT/'artifacts/native-launcher-1.99-outcome-v1.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='physical_Fabric_title_in_Safe_Mode_Controlify_installed_but_not_loaded',collection=bind(base/'receipt.json'),selection=bind(selection),runId=run,log=bind(log),loadedMods=mods,safeMode=True,installedTopLevelJars=49,controlifyInstalled=True,controlifyLoaded=False,controllerInputPhysicallyReportedWorking=False,titlePhysicallyReported=True,titleStableLogObserved=True,c1GameMethodCompiledObserved=True,archivePoolRetainedAndPeak=8,fabulouslyOptimizedLoaded=False,fullPackStartupVerified=False,worldOrControllerVerification=False,normalExitNotEstablished=True,userReport='Title screen; no controller response at all',diagnosis='Safe Mode selects safe-mode-empty-mods, excluding Controlify and all49 installed user mods. This run does not exercise the Controlify GLFW backend.',nextAction='User retries existing1.99 with Safe Mode OFF. No extra PKG is required for that check. Preserve any first normal-pack failure separately.'),indent=2)+'\n');print(target)
