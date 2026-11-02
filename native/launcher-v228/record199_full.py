from common import ROOT,bind
from pathlib import Path
import json
base=Path('G:/OrbisCraft-Builds/native-launcher-console-2.27/all-20261023T185305733674Z')
target=ROOT/'artifacts/native-launcher-1.99-outcome-v2.json';assert not target.exists()
runs=[]
for run in ['1792780600330619','1792780836327891']:
 log=base/run/f'v199-{run}-minecraft.log';text=log.read_text(errors='replace')
 line=next(x for x in text.splitlines()if x.startswith('ORBIS_FABRIC_INITIALIZED '));mods=json.loads(line.split(' ',1)[1])['mods'].split(',')
 assert len(mods)==148 and 'controlify@1.6.0+1.20'in mods and 'sodium@0.4.10+build.27'in mods
 assert all(x in text for x in ['actual_title_screen_stable_no_loading_overlay','Initializing Controlify','Loading Controlify config','Failed to start controller HID service','libjnidispatch.so'])
 assert 'Discovering and initializing controllers'not in text
 runs.append(dict(runId=run,log=bind(log),loadedModEntries=len(mods),controlifyLoaded=True,titleStableObserved=True,discoveryLogAbsent=True,hidJnaUnavailableCaughtBeforeSuccessfulTitle=True,worldGameplayVerified=False,controllerPhysicalInputVerified=False,normalExitNotEstablished=True))
config=Path('G:/OrbisCraft-Builds/controlify-2.27/current-config-sanitized.json');flags=json.loads(config.read_text())
target.write_text(json.dumps(dict(schema=2,status='physical_full_FO_Fabric_titles_Controlify_loaded_but_controller_discovery_deferred',collection=bind(base/'receipt.json'),priorSeparateSafeModeRun=bind(ROOT/'artifacts/native-launcher-1.99-outcome-v1.json'),runs=runs,sanitizedConfiguration=bind(config),installedTopLevelPackJars=49,modCountsIncludeNestedLibraries=True,userReport='Retried with Safe Mode OFF; still no controller response; remove Safe Mode.',confirmedConfiguration='delegate_setup=true; no stored controller entries. Upstream defers discovery until Controlify settings is opened.',upstreamControlifyJarSha256='dc15458c8b628ae500533cab988122512ab58c0206ee49e253db837dbfa35eb7',remainingUnverified='Physical GLFW discovery, selection/calibration, buttons and analog axes after startup config repair.',newCandidate='2.27 removes automatic/manual recovery-mode mod exclusion and applies a backed-up one-time Controlify GLFW configuration migration. No custom controller mod.'),indent=2)+'\n');print(target)
