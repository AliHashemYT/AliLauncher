"""Run final compiled tick-index correctness/stress benchmark and bind physical evidence."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,re
bp=ROOT/"artifacts/native-launcher-build-2.27-v8.json";b=json.loads(bp.read_text(encoding="utf8"));cp=Path(b["outputDirectory"])/"classes"
out=Path("G:/OrbisCraft-Builds/server-work-2.27")/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ");out.mkdir(parents=True)
source=ROOT/"native/legacy-runtime-v227/reference/TickIndexReference.java";jdk=ROOT/".deps/jdk-17.0.16+8/bin";env=os.environ.copy()
for k in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(k,None)
commands=[];text=""
for label,cmd in [("compile",[jdk/"javac.exe","-encoding","UTF-8","-cp",cp,"-d",out/"classes",source]),("run",[jdk/"java.exe","-Xverify:all","-XX:TieredStopAtLevel=1","-cp",str(out/"classes")+os.pathsep+str(cp),"TickIndexReference"])]:
 cmd=list(map(str,cmd));r=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding="utf8",timeout=70);p=out/(label+".log");p.write_text(r.stdout+r.stderr,encoding="utf8");commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(p)));assert r.returncode==0,str(p);text=r.stdout
assert "TICK_INDEX_PASS" in text
oldMs=float(re.search(r"originalMs=([0-9.]+)",text)[1]);newMs=float(re.search(r"indexedMs=([0-9.]+)",text)[1]);assert newMs>0
stop=ROOT/"artifacts/launcher-forge-stop-reference-2.27-v8.json";d=json.loads(stop.read_text(encoding="utf8"));assert d["build"]==bind(bp) and d["cooperativeBoundaryOriginalTaskOnOwnerPass"]
target=ROOT/"artifacts/launcher-server-work-reference-2.27-v8.json";assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),physical226=bind(ROOT/"artifacts/native-launcher-2.26-outcome-v1.json"),stopReference=bind(stop),testSource=bind(source),source=bind(__file__),commands=commands,entries=120000,queries=300,oldScanMs=oldMs,indexQueryMs=newMs,syntheticHostBenchmark=True,physicalSpeedupClaimed=False,orderedSelectionMatches=True,removalAndNegativeBoundsAndCloneAddAllAndFailfastPass=True,terrainOrWorldgenAlgorithmChanged=False,worldSaveWritesAndDurabilityChanged=False,renderDistanceChanged=False,outputDirectory=str(out)),indent=2)+"\n",encoding="utf8");print(target)
