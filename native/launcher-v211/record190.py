"""Preserve actual 1.90 failure evidence without inventing a fault instruction."""
from common import ROOT,bind
from pathlib import Path
import json,re

target=ROOT/'artifacts/native-launcher-1.90-outcome-v1.json';assert not target.exists()
receipt=Path('H:/PS4-Java-Builds/native-launcher-console-1.90/all-20261023T104152958549Z/receipt.json')
supplement=Path('G:/OrbisCraft-Builds/native-launcher-console-2.11/all-20261023T104500442671Z/receipt.json')
build=ROOT/'artifacts/native-launcher-build-1.90-v1.json';b=json.loads(build.read_text())
log=receipt.parent/'frontend/service-bootstrap-1.90.log';text=log.read_text()
assert text.count('C1 JNI_CreateJavaVM begin')==2 and 'C1 JNI_CreateJavaVM returned'not in text
assert text.count('Runtime image configuration result 0')==4 and 'Service VM result'not in text
parts=re.split(r'(?m)^\d+ C1 source-built image SHA256\n',text)[1:];assert len(parts)==2
runs=[]
ids=['1792752062230008','1792752082851842']
for run,t in zip(ids,parts):
 phases=list(re.finditer(r'(\d+) C1 VM phase (\d+)',t));assert phases and phases[-1][2]=='1009'
 assert 'C1 VM phase 158' in t and 'C1 VM phase 160'not in t
 runs.append(dict(runId=run,lastVmInitMilestone=158,milestoneSource='call_initPhase2(CHECK_JNI_ERR)',lastInternalTracePhase=1009,lastLogUnixSeconds=int(phases[-1][1]),jvmCreateReturned=False,accountEntered=False,saveDataEntered=False))
contract=json.loads((ROOT/'artifacts/runtime-image-contract-1.90-v1.json').read_text());folder=Path(contract['source']['path']).parent
old=(folder/'old-disassembly.txt').read_text().splitlines()[2:];new=(folder/'new-disassembly.txt').read_text().splitlines()[2:]
assert [x.replace('0x2214a51','0x235ce8c').replace('0x2214A51','0x235CE8C')for x in old]==new
result=dict(schema=1,status='physical_startup_crash_reproduced_twice_before_account_UI',build=bind(build),package=bind(ROOT/'artifacts/native-launcher-package-1.90-v1.json'),archive=bind(receipt),supplementalArchive=bind(supplement),startupLog=bind(log),runs=runs,workingImageGuardRepairPassedOnPs4=True,nativeImageGuardObjectInstructionDelta='Only six old/new image-size immediates differ in full disassembly; all other instructions/relocations match',oldObjectDisassembly=bind(folder/'old-disassembly.txt'),newObjectDisassembly=bind(folder/'new-disassembly.txt'),lastConfirmedOperation='System.initPhase2 / module-system boot with expanded 1.89 image',exactSignalAndFaultInstructionKnown=False,noPerRunFatalReport=True,missingFaultCaptureCause='Frontend branch starts its service JVM before main.c reaches the game-only fault handler installation.',saveDataOrMicrosoftFaultEstablished=False,watchdogExpiryEstablished=False,proposedRepair='Restore exact physical1.88 boot image and native archive. Add source-built SQL/JNDI/DNS/compiler APIs through standard module path and an explicit platform-loader module-name policy. Install frontend fault capture before JNI_CreateJavaVM.',claimLimit='Logs identify the initialization phase and regression boundary, not the precise native fault instruction. Repair effectiveness requires physical PS4 verification.',existingWorldsModified=False,rescueModified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
