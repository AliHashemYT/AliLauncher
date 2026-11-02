from pathlib import Path
from datetime import datetime,timezone
import json,zipfile,subprocess,os,hashlib,shutil
import patch_recipe
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent;JDK=ROOT/".deps/jdk-17.0.16+8/bin"
BASE=json.loads((ROOT/"artifacts/native-launcher-build-1.85-v4.json").read_text());REF=json.loads((ROOT/"artifacts/native-fabric-reference-1.86-v3.json").read_text());SEED=json.loads((ROOT/"artifacts/launcher-mod-compat-2.02-v1.json").read_text())
OUT=Path("G:/OrbisCraft-Builds/fabric-combined-reference-2.24")/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ");OUT.mkdir(parents=True)
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
env=dict(os.environ)
for k in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(k,None)
commands=[]
def run(command,label,timeout=180):
 command=list(map(str,command));p=subprocess.run(command,cwd=OUT,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout);log=OUT/(label+".log");log.write_text(p.stdout+p.stderr,encoding="utf-8");commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)))
 if p.returncode:raise RuntimeError(str(log))
 print(label+" passed",flush=True);return p.stdout+p.stderr
tree=Path(SEED["packageRoot"])/"runtime/fabric";fabric=[p for p in tree.glob("*.jar")if not p.name.startswith("minecraft-")];client=Path(REF["privateDerivedClient"]["path"])
game=OUT/"game";shutil.copytree(tree/"default-mods",game/"mods",copy_function=shutil.copyfile);shutil.copyfile(REF["probeMod"]["path"],game/"mods"/"boot-probe.jar");shutil.copytree(tree/"default-config",game/"config")
libraries=[p for p in Path("D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries").rglob("*.jar")if "-natives-"not in p.name]
nativeJars=[p for p in Path("D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries").rglob("*.jar")if p.name.endswith("-natives-windows.jar")]
source=OUT/"source";source.mkdir();sources=[]
BUILD=json.loads((ROOT/"artifacts/native-launcher-build-2.24-v2.json").read_text())
for row in BUILD["javaSources"]:
 p=Path(row["path"]);dest=source/p.name;dest.write_text(p.read_text());sources.append(dest)
for name in ["FabricBoot.java","FabricNames.java","FabricEvents.java","BootReference.java","CombinedReference.java","ControllerInventory.java","ControlifyProfilePolicy.java","InstanceSelectionReference.java"]:shutil.copyfile(HERE/name,source/name);sources.append(source/name)
legacy=json.loads((ROOT/"artifacts/launcher-legacy-payloads-2.16-v1.json").read_text())
legacyBackends=[Path(r["path"])for n,r in legacy["payloads"].items()if n.endswith("-backend.jar")]
cp=os.pathsep.join(map(str,[*fabric,*libraries,*legacyBackends]));classes=OUT/"classes"
run([JDK/"javac.exe","-proc:none","--add-exports","java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED","--add-exports","java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED","-cp",cp,"-d",classes,*sources],"compile-entire-namespace-adapted-Orbis-bridge")
jar=OUT/"orbis-fabric-game-bridge.jar";run([JDK/"jar.exe","--create","--date","2026-10-23T00:00:00Z","--file",jar,"-C",classes,"."],"package-exact-generated-bridge")
finalClasses=Path(BUILD["outputDirectory"])/"classes"
classpath=os.pathsep.join(map(str,[finalClasses,jar,*fabric,client,*libraries,*nativeJars]))
MODULES=json.loads((ROOT/"artifacts/launcher-modules-1.89-v3.json").read_text())
HTTP=json.loads((ROOT/"artifacts/launcher-modulepath-1.95-v1.json").read_text())
modules=MODULES["allModules"]+["java.net.http"]
limited=["--limit-modules",",".join(modules),"--add-modules",",".join(modules)]
limited += ["--add-exports","java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED","--add-exports","java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED"]
limited += ["--patch-module","java.net.http="+HTTP["httpCompiledClasses"]]
for name,path in MODULES["compiledClasses"].items():limited += ["--patch-module",name+"="+path]
limited += ["--patch-module","jdk.zipfs="+str(Path(json.loads(Path(SEED["baseline"]["path"]).read_text())["outputDirectory"])/"zipfs-classes")]
ARCHIVE=json.loads((ROOT/"artifacts/launcher-archive-pool-1.99-v2.json").read_text())
limited += ["--patch-module","java.base="+str(Path(ARCHIVE["outputDirectory"])/"classes"),"--add-opens","java.base/java.util.zip=ALL-UNNAMED","-Dps4java.zipfile.pool.enabled=true"]
COLOR=json.loads((ROOT/"artifacts/launcher-headless-color-2.01-v1.json").read_text());limited += ["--patch-module","java.desktop="+str(Path(COLOR["outputDirectory"])/"classes")]
s=run([JDK/"java.exe",*limited,"-Xms256m","-Xmx1536m","-Xverify:all","-Dps4java.gameLogging=D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1/run-20261020T224255252551Z/game-log4j2.xml","-Djava.awt.headless=true","-Dfabric.log.disableAnsi=true","-Dfabric.gameVersion=1.20.1","-Dfabric.gameJarPath.client="+str(client),"-Dorg.lwjgl.system.allocator=system","-cp",classpath,"org.ps4java.fabric.CombinedReference","--version","1.20.1","--gameDir",game,"--assetsDir","D:/PS4-Java-Builds/minecraft-launch-content-v1/assets","--assetIndex","5","--username","OrbisCraftDemo","--uuid","00000000000030008000000000000000","--accessToken","","--demo"],"real-Fabric-API-Lithium-FerriteCore-upstream-Controlify-YACL-Knot-Mixin",360)
assert "FABRIC_COMBINED_REFERENCE_PASS"in s
selection=run([JDK/"java.exe","-Xverify:all","-cp",classpath,"org.ps4java.launch.InstanceSelectionReference",OUT/"legacy-selection"],"actual-instance-selection-ignores-legacy-recovery-flag",180);assert "INSTANCE_SELECTION_REFERENCE_PASS"in selection
fo=json.loads((ROOT/"artifacts/fabulously-optimized-seed-1.96-v1.json").read_text());foTree=Path(fo["packageRoot"])/"runtime/fabric/fabulously-optimized-5.2.8"
foGame=OUT/"fo-game";shutil.copytree(foTree,foGame);shutil.copyfile(REF["probeMod"]["path"],foGame/"mods/boot-probe.jar")
run([JDK/"javac.exe","-proc:none","-cp",str(finalClasses)+os.pathsep+str(jar)+os.pathsep+cp,"-d",classes,HERE/"FoReference.java",HERE/"ModCompatibilityReference.java",HERE/"PipelineProfileReference.java",HERE/"StreamingReference.java"],"compile-real-FO-pack-reference")
foCp=os.pathsep.join(map(str,[finalClasses,classes,*fabric,client,*libraries,*nativeJars]))
foCommand=[JDK/"java.exe",*limited,"-Xms256m","-Xmx2048m","-XX:CompressedClassSpaceSize=64m","-XX:MaxMetaspaceSize=192m","-Xverify:all","-Dps4java.gameLogging=D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1/run-20261020T224255252551Z/game-log4j2.xml","-Djava.awt.headless=true","-Dfabric.log.disableAnsi=true","-Dfabric.gameVersion=1.20.1","-Dfabric.gameJarPath.client="+str(client),"-Dorg.lwjgl.system.allocator=system","-cp",foCp,"org.ps4java.fabric.FoReference","--version","1.20.1","--gameDir",foGame,"--assetsDir","D:/PS4-Java-Builds/minecraft-launch-content-v1/assets","--assetIndex","5","--username","OrbisCraftDemo","--uuid","00000000000030008000000000000000","--accessToken","","--demo"]
foResult=run(foCommand,"real-FO49-upstream-mods-Knot-Mixin-resources-entrypoint-classes",360);assert "FO_REFERENCE_PASS"in foResult and "YACL_COLOR_REFERENCE_PASS actualUpstreamMethod=true"in foResult

target=ROOT/"artifacts/native-fabric-combined-reference-2.24-v2.json";assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status="real_Fabric_upstream_Controlify_mod_resolution_game_Mixin_config_PC_pass",outputDirectory=str(OUT),seed=bind(ROOT/"artifacts/launcher-mod-compat-2.02-v1.json"),bridge=bind(jar),finalBuild=bind(ROOT/"artifacts/native-launcher-build-2.24-v2.json"),exactFinalBridgeJar=BUILD["observerJar"],httpModulePolicy=bind(ROOT/"artifacts/launcher-modulepath-1.95-v1.json"),sourceHttpBytecodeUsed=True,finalCompiledClassesFirstOnClasspath=True,javaSources=[bind(p)for p in sources],patchRecipe=bind(HERE/"patch_recipe.py"),commands=commands,mods=["fabric-api","lithium","ferritecore","controlify","yet_another_config_lib_v3"],fabulouslyOptimizedSeed=bind(ROOT/"artifacts/fabulously-optimized-seed-1.96-v1.json"),fo49ModReferencePassed=True,archivePool=bind(ROOT/"artifacts/launcher-archive-pool-1.99-v2.json"),archivePoolBytecodeActuallyExecuted=True,legacyRecoveryFlagIgnoredAndModsRetained=True,manualControllerInitializerInvokedWithoutGameMain=False,physicalPs4Verified=False,performanceMeasured=False,fullGameStarted=False,renderingVerified=False),indent=2)+"\n");print(target)
