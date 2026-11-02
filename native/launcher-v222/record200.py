from common import ROOT,bind
from pathlib import Path
import json
target=ROOT/'artifacts/native-launcher-2.00-outcome-v1.json';assert not target.exists()
base=Path('H:/PS4-Java-Builds/native-launcher-console-2.00/all-20261023T191120346712Z');run='1792782440261918';folder=base/run
log=folder/f'v200-{run}-minecraft.log';text=log.read_text(errors='replace');exitPath=folder/f'v200-{run}-minecraft-exit.json';result=json.loads(exitPath.read_text())
assert result['buildId']=='622f8abd-cdc7-44d9-b9d2-c2101834f7ea'and result['requestedExitCode']==-1 and result['status']=='actual_jvm_exit_hook'
assert all(s in text for s in ['ORBIS_CONTROLIFY_CONFIG status=applied','ORBIS_CONTROLLER_INVENTORY present=1 mapped=1 orbisDs4=1','Description: Rendering screen','java.lang.NoClassDefFoundError: java/awt/Toolkit','java.awt.Color.<clinit>(Color.java:277)','AbstractWidget.multiplyColor','TickBoxController$TickBoxControllerElement.drawHoveredControl','screen:dev.isxander.yacl3.gui.YACLScreen'])
assert (folder/f'v200-{run}-fault.json').stat().st_size==0 and not result['interactiveSession']['gameplayDeadlineEnabled']
rows=[]
for p in sorted(folder.iterdir()):rows.append(bind(p))
target.write_text(json.dumps(dict(schema=1,status='physical_controller_input_confirmed_then_YACL_settings_Color_Toolkit_Java_crash',collection=bind(base/'receipt.json'),runId=run,buildId=result['buildId'],runFiles=rows,upstreamControlifyMigrationApplied=True,glfwInventory=dict(present=1,mapped=1,orbisDs4=1),userPhysicalResult='Controller works; entering settings menus returned home.',controllerInputPhysicallyReportedWorking=True,worldGameplayOrSaveNotTested=True,fatalException='java.lang.NoClassDefFoundError: java/awt/Toolkit',fatalLocation='java.awt.Color.<clinit> -> YACL AbstractWidget.multiplyColor -> TickBoxController hovered drawing -> Rendering screen',exitReason='Minecraft crash handler invokes JVM exit(-1)',exitHook=result['status'],requestedExitCode=-1,nativeFaultRecordEmpty=True,watchdogOrGameplayDeadlineNotCause=True,heapOomNotInFatalChain=True,optionalPreviewFailure='Two caught YACL animated WEBP preview preparations fail because the explicitly limited ImageIO native provider is unavailable. Not the terminal Color crash.',remaining='Headless color math path repair; physical repeated menu/controller/settings and world/save checks after candidate.'),indent=2)+'\n');print(target)
