"""Actual production Fabric/Knot/Mixin integration on the locally installed signed game.
This is a PC boot/transform proof, deliberately not PS4 gameplay certification."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,hashlib,zipfile,subprocess,shutil
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
R=json.loads((ROOT/"artifacts/native-fabric-dependencies-1.86-v1.json").read_text())
BASE=json.loads((ROOT/"artifacts/native-launcher-build-1.85-v4.json").read_text())
OUT=Path("H:/PS4-Java-Builds/fabric-reference-1.86")/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ");OUT.mkdir(parents=True)
JDK=ROOT/".deps/jdk-17.0.16+8/bin"
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
commands=[];env=dict(os.environ)
for k in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(k,None)
def run(command,label,timeout=240):
 command=list(map(str,command));p=subprocess.run(command,cwd=OUT,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
 log=OUT/(label+".log");log.write_text(p.stdout+p.stderr,encoding="utf-8");commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)))
 if p.returncode:raise RuntimeError(str(log))
 print(label+" passed",flush=True);return p.stdout+p.stderr
fabric=[Path(row["path"])for row in R["libraries"]]
for row in R["libraries"]:assert bind(row["path"])["sha256"]==row["sha256"]
cp=os.pathsep.join(map(str,fabric))
classes=OUT/"classes";mods=OUT/"probe-classes";game=OUT/"game";(game/"mods").mkdir(parents=True)
portclasses=OUT/"port-classes"
run([JDK/"javac.exe","-proc:none","-cp",cp,"-d",portclasses,HERE/"PatchKnot.java"],"compile-narrow-knot-class-ownership-port")
upstream=next(p for p in fabric if p.name=="fabric-loader-0.16.14.jar")
with zipfile.ZipFile(upstream)as z:delegateHash=hashlib.sha256(z.read("net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class")).hexdigest()
ported=OUT/"fabric-loader-0.16.14-orbis.1.jar"
run([JDK/"java.exe","-cp",str(portclasses)+os.pathsep+cp,"org.ps4java.fabric.PatchKnot",upstream,ported,delegateHash],"patch-exact-upstream-knot-for-existing-jni-class-ownership")
fabric=[ported if p==upstream else p for p in fabric];cp=os.pathsep.join(map(str,fabric))
run([JDK/"javac.exe","-proc:none","-cp",cp,"-d",classes,HERE/"FabricBoot.java",HERE/"BootReference.java",HERE/"FabricNames.java"],"compile-real-fabric-bridge")
run([JDK/"javac.exe","-proc:none","-cp",cp,"-d",mods,HERE/"ProbeMod.java",HERE/"SharedConstantsMixin.java"],"compile-mixin-probe-mod")
(mods/"fabric.mod.json").write_text(json.dumps(dict(schemaVersion=1,id="orbiscraft_boot_probe",version="1.0.0",name="OrbisCraft actual Fabric/Mixin boot proof",environment="client",entrypoints={"preLaunch":["org.ps4java.fabric.probe.ProbeMod"]},mixins=["orbis-probe.mixins.json"],depends={"fabricloader":">=0.16.14","minecraft":"1.20.1","java":">=17"})))
(mods/"orbis-probe.mixins.json").write_text(json.dumps(dict(required=True,minVersion="0.8",package="org.ps4java.fabric.probe.mixin",compatibilityLevel="JAVA_17",client=["SharedConstantsMixin"],injectors={"defaultRequire":1})))
probe=game/"mods/orbiscraft-boot-probe-1.0.0.jar";run([JDK/"jar.exe","--create","--file",probe,"-C",mods,"."],"package-actual-mod")
# Three exact runtime gameplay compatibility patches. Profiling remains disabled in this path.
patchclasses=OUT/"patch-classes"
run([JDK/"javac.exe","--add-exports","java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED","--add-exports","java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED","-cp",BASE["observerJar"]["path"],"-d",patchclasses,HERE/"PreparePatchedClient.java",HERE/"InlineFabricHooks.java"],"compile-pre-remap-preparer")
original=ROOT/".deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar";derived=OUT/"minecraft-1.20.1-orbis-derived.jar"
before=bind(original)
patch=run([JDK/"java.exe","--add-exports","java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED","--add-exports","java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED","-Dps4java.chunk.profile=false","-cp",str(patchclasses)+os.pathsep+BASE["observerJar"]["path"],"org.ps4java.fabric.PreparePatchedClient",original,derived],"validate-signed-original-and-apply-orbis-pre-remap")
assert bind(original)==before
libraries=list((Path("D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries")).rglob("*.jar"))
libraries=[p for p in libraries if "-natives-"not in p.name]
compat=Path(BASE["minecraftLaunchPayloads"]["runtime/ps4-gameplay-compat.jar"]["path"])
classpath=os.pathsep.join(map(str,[classes,*fabric,derived,*libraries,Path(BASE["observerJar"]["path"]),compat]))
boot=run([JDK/"java.exe","-Xms256m","-Xmx1536m","-Djava.awt.headless=true","-Dfabric.log.disableAnsi=true","-Dfabric.gameVersion=1.20.1","-Dfabric.gameJarPath.client="+str(derived),"-cp",classpath,"org.ps4java.fabric.BootReference","--version","1.20.1","--gameDir",game,"--assetsDir","D:/PS4-Java-Builds/minecraft-launch-content-v1/assets","--assetIndex","5","--username","OrbisCraftDemo","--uuid","00000000000030008000000000000000","--accessToken","","--demo"],"genuine-knot-init-mod-resolution-and-game-mixin",360)
assert "FABRIC_BOOT_REFERENCE_PASS"in boot
result=dict(schema=1,status="genuine_production_Fabric_Knot_Mixin_mod_entrypoint_PC_reference_pass",outputDirectory=str(OUT),dependencies=bind(ROOT/"artifacts/native-fabric-dependencies-1.86-v1.json"),baseline=bind(ROOT/"artifacts/native-launcher-build-1.85-v4.json"),signedOriginal=before,privateDerivedClient=bind(derived),portedFabricLoader=bind(ported),upstreamDelegateHash=delegateHash,probeMod=bind(probe),sources=[bind(p)for p in HERE.glob("*.java")],commands=commands,physicalPs4Tested=False,minecraftClientMainInvoked=False,gpuTested=False,licensedOwnershipSpoofed=False,originalGameModified=False,probeModIsPerformanceMod=False,classpathIsolationDisabledForInitialReference=False)
target=ROOT/"artifacts/native-fabric-reference-1.86-v3.json";assert not target.exists();target.write_text(json.dumps(result,indent=2)+"\n");print(target)
