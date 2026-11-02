"""Stage a real Fabric experiment; exact jars and licenses, no physical compatibility claim."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,hashlib,urllib.request,zipfile,subprocess,shutil
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
OUT=Path("H:/PS4-Java-Builds/fabric-seed-1.86")/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ");OUT.mkdir(parents=True)
R=json.loads((ROOT/"artifacts/native-fabric-reference-1.86-v3.json").read_text());D=json.loads((ROOT/"artifacts/native-fabric-dependencies-1.86-v1.json").read_text());C=json.loads((ROOT/"artifacts/native-launcher-candidates-1.85-v1.json").read_text())
JDK=ROOT/".deps/jdk-17.0.16+8/bin";env=dict(os.environ)
for key in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(key,None)
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def fetch(url,path,maximum=12*1024*1024):
 assert url.startswith("https://")
 with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"OrbisCraft/1.86 (native PS4 integration)"}),timeout=45) as response:
  assert response.url.startswith("https://");data=response.read(maximum+1)
 assert len(data)<=maximum;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);return data
commands=[]
def run(command,label):
 command=list(map(str,command));p=subprocess.run(command,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120);log=OUT/(label+".log");log.write_text(p.stdout+p.stderr);commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+" passed",flush=True);return p.stdout+p.stderr
tree=OUT/"package/runtime/fabric";tree.mkdir(parents=True)
for lib in D["libraries"]:
 p=Path(R["portedFabricLoader"]["path"]) if lib["coordinate"]=="net.fabricmc:fabric-loader:0.16.14" else Path(lib["path"])
 if lib["coordinate"]=="net.fabricmc:fabric-loader:0.16.14":assert bind(p)==R["portedFabricLoader"]
 else:assert bind(p)["sha256"]==lib["sha256"]
 shutil.copyfile(p,tree/p.name)
client=Path(R["privateDerivedClient"]["path"]);assert bind(client)==R["privateDerivedClient"];shutil.copyfile(client,tree/"minecraft-1.20.1-orbis-official.jar")
mods=tree/"default-mods";mods.mkdir()
installed={};metadata=[]
for slug in ["fabric-api","lithium","ferrite-core"]:
 candidate=next(x for x in C["candidates"]if x["project"]==slug);f=next(x for x in candidate["files"]if x["primary"])
 data=fetch(f["url"],mods/f["filename"]);assert len(data)==f["size"]
 for algorithm,expected in f["hashes"].items():assert hashlib.new(algorithm,data).hexdigest()==expected
 projectPath=OUT/(slug+"-project.json");project=json.loads(fetch("https://api.modrinth.com/v2/project/"+slug,projectPath));assert project["license"]["id"]!="LicenseRef-All-Rights-Reserved"
 with zipfile.ZipFile(mods/f["filename"])as z:
  info=json.loads(z.read("fabric.mod.json"));licenses=[n for n in z.namelist()if "license"in n.lower()or"copying"in n.lower()]
  natives=[n for n in z.namelist()if n.lower().endswith((".dll",".so",".dylib",".prx",".sprx"))];assert not natives
 row=dict(project=slug,projectId=project["id"],versionId=candidate["versionId"],name=info.get("name",slug),modId=info["id"],version=info["version"],filename=f["filename"],sha256=hashlib.sha256(data).hexdigest(),sha512=hashlib.sha512(data).hexdigest(),url=f["url"],license=project["license"],embeddedLicensePaths=licenses,depends=info.get("depends",{}),ps4Compatibility="Experimental",physicalPs4Verified=False,desktopNativeFiles=natives)
 metadata.append(row);installed[project["id"]]=dict(versionId=candidate["versionId"],name=row["name"],filename=f["filename"],hashes=dict(sha512=row["sha512"],sha256=row["sha256"]),dependencies=candidate["dependencies"],enabled=True,ps4Compatibility="Experimental",physicalPs4Verified=False)
cp=os.pathsep.join([*(str(p)for p in tree.glob("*.jar")),str(ROOT/"DUMMY")])
# Compiler-only host LWJGL classes; the actual mod resolves the existing native Orbis parent classes.
desktop=Path("D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries")
cp+=os.pathsep+os.pathsep.join(str(p)for p in desktop.rglob("*.jar")if "-natives-"not in p.name)
classes=OUT/"controller-classes";helpers=OUT/"helper-classes"
run([JDK/"javac.exe","-proc:none","-cp",cp,"-d",helpers,HERE/"FabricNames.java"],"compile-namespace-adapter")
run([JDK/"javac.exe","-proc:none","-cp",cp+os.pathsep+str(helpers),"-d",classes,HERE/"ControllerLogic.java",HERE/"OrbisController.java",HERE/"ControllerMixin.java"],"compile-real-Orbis-Fabric-controller")
run([JDK/"javac.exe","-cp",classes,"-d",OUT/"logic-reference",HERE/"ControllerLogicReference.java"],"compile-controller-state-reference")
logic=run([JDK/"java.exe","-Xverify:all","-cp",str(classes)+os.pathsep+str(OUT/"logic-reference"),"org.orbiscraft.controller.ControllerLogicReference"],"controller-neutral-release-reconnect-reference");assert"CONTROLLER_LOGIC_REFERENCE_PASS"in logic
(classes/"fabric.mod.json").write_text(json.dumps(dict(schemaVersion=1,id="orbiscraft_controller",version="0.1.0",name="OrbisCraft Native Controller",description="Experimental native ScePad-backed GLFW controller integration; no desktop SDL native libraries.",license="MIT",environment="client",entrypoints={"client":["org.orbiscraft.controller.OrbisController"]},mixins=["orbiscraft-controller.mixins.json"],depends={"fabricloader":">=0.16.14","minecraft":"1.20.1","java":">=17"}),indent=2))
(classes/"orbiscraft-controller.mixins.json").write_text(json.dumps(dict(required=True,minVersion="0.8",package="org.orbiscraft.controller.mixin",compatibilityLevel="JAVA_17",client=["ControllerMixin"],injectors={"defaultRequire":1}),indent=2))
(classes/"LICENSE").write_text("MIT License\n\nCopyright (c) 2026 OrbisCraft contributors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the \"Software\"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.\n")
controller=mods/"orbiscraft-native-controller-0.1.0.jar";run([JDK/"jar.exe","--create","--date","2026-10-23T00:00:00Z","--file",controller,"-C",classes,"."],"package-real-Orbis-controller-mod")
installed["local:orbiscraft_controller"]=dict(versionId="0.1.0",name="OrbisCraft Native Controller",filename=controller.name,hashes=dict(sha256=bind(controller)["sha256"]),dependencies=[],enabled=True,ps4Compatibility="Experimental",physicalPs4Verified=False)
(mods/".orbiscraft-installed.json").write_text(json.dumps(installed,indent=2)+"\n")
ready=dict(schema="1",minecraft="1.20.1",loader="fabric",fabricLoader="0.16.14",compatibility="Experimental",physicalPs4Verified="false",client="/app0/runtime/fabric/minecraft-1.20.1-orbis-official.jar",clientSha256=bind(tree/"minecraft-1.20.1-orbis-official.jar")["sha256"],modCount="4",jniParentPrefixes="org.lwjgl.,org.ps4java.launch.",defaultModDirectory="/app0/runtime/fabric/default-mods")
(tree/"ready.ini").write_text("".join(k+"="+v+"\n"for k,v in ready.items()))
(tree/"SOURCE-NOTICE.txt").write_text("Fabric Loader0.16.14 Apache-2.0: one narrow KnotClassDelegate.loadClass ownership patch retains Orbis JNI's registered classes in the parent. Upstream signed binaries were downloaded with TLS and verified against published hashes, then locally derived; signatures of the modified derivative are removed, never asserted valid. Sources/patch: native/launcher-v186/fabric/PatchKnot.java. Existing signedMinecraft1.20.1 client remains unchanged; its private local derivative preapplies three exact Orbis compatibility patches before Fabric official-to-intermediary remapping. Minecraft assets/code are NOT public redistribution material. Mod licenses and exact metadata are retained in seed receipt.\n")
files=[dict(packagePath=str(p.relative_to(OUT/"package")).replace("\\","/"),**bind(p))for p in tree.rglob("*")if p.is_file()]
result=dict(schema=1,status="real_Fabric_modded_default_experimental_seed_PC_compile_pass_physical_validation_required",outputDirectory=str(OUT),packageRoot=str(OUT/"package"),ready=bind(tree/"ready.ini"),files=files,modrinthMods=metadata,installedManifest=bind(mods/".orbiscraft-installed.json"),controller=bind(controller),controllerLimits=["Physical PS4 certification pending","In-game chat still needs physical keyboard; game OSK not implemented","Controller mod can disable itself after runtime error; keyboard/mouse/launcher remain"],commands=commands,reference=bind(ROOT/"artifacts/native-fabric-reference-1.86-v3.json"),sources=[bind(p)for p in HERE.glob("*.java")],physicalPs4Tested=False,performanceGainMeasured=False,controlifyPorted=False,optimizationModsHavePhysicalCompatibilityProof=False,sourceGameOriginal=R["signedOriginal"],derivedGameRedistributable=False)
target=ROOT/"artifacts/native-fabric-seed-1.86-v2.json";assert not target.exists();target.write_text(json.dumps(result,indent=2)+"\n");print(target)
