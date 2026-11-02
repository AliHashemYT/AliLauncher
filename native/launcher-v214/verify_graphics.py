"""Failure injection over genuine pinned Sodium; isolated GL fixtures are explicitly not hardware tests."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,zipfile

bp=ROOT/'artifacts/native-launcher-build-2.14-v1.json';b=json.loads(bp.read_text());out=Path('G:/OrbisCraft-Builds/graphics-reference-2.14')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
target=ROOT/'artifacts/launcher-graphics-reference-2.14-v1.json';assert not target.exists()
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
classes=Path(b['outputDirectory'])/'classes';libs=[p for p in Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries').rglob('*.jar')if '-natives-'not in p.name]
fabric=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());libs+=list((Path(fabric['packageRoot'])/'runtime/fabric').glob('*.jar'))
cp=os.pathsep.join(map(str,[classes,*libs]));steps=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);steps.append(dict(command=c,exitCode=r.returncode,log=bind(log)));print(label,r.returncode,flush=True);assert not r.returncode,r.stdout[-3000:]+r.stderr[-3000:];return r.stdout
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'fabric/GraphicsReference.java'],'compile-genuine-arena-test')
seed=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());jar=next((Path(seed['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8/mods').glob('sodium-fabric*'))
flags=['-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED']
run([jdk/'java.exe',*flags,'-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.launch.GraphicsReference',jar],'genuine-Sodium-growth-rollback-offsets-sentinel-data')
fixtures=out/'fixtures';fixtures.mkdir()
stubs={
 'enn.java':'public class enn{public static Object target;public static enn N(){return new enn();}public Object f(){return target;}}',
 'org/lwjgl/opengl/GL15C.java':'package org.lwjgl.opengl;public final class GL15C{public static final int GL_BUFFER_SIZE=34660;public static int failures;public static long size;public static void glBufferData(int t,long s,int u){if(failures-->0)return;size=s;}public static void glBufferData(int t,java.nio.ByteBuffer b,int u){glBufferData(t,(long)b.remaining(),u);}public static int glGetBufferParameteri(int t,int p){return (int)size;}}',
 'org/lwjgl/opengl/GL11C.java':'package org.lwjgl.opengl;public final class GL11C{public static final int GL_OUT_OF_MEMORY=1285;public static int glGetError(){return 0;}public static int finishes;public static void glFinish(){finishes++;}}',
 'org/lwjgl/glfw/GLFW.java':'package org.lwjgl.glfw;public final class GLFW{public static int rollbacks,width,height;public static long glfwGetCurrentContext(){return 1;}public static void glfwSetWindowSize(long w,int x,int y){rollbacks++;width=x;height=y;}}'}
for n,s in stubs.items():p=fixtures/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'boundary-classes',*[fixtures/n for n in stubs],HERE/'fabric/GraphicsBoundaryReference.java'],'compile-separate-GL-boundary-fixtures')
run([jdk/'java.exe',*flags,'-cp',str(out/'boundary-classes')+os.pathsep+cp,'GraphicsBoundaryReference'],'framebuffer-failure-rollback-and-storage-check-contract')
# Confirm all original mods are retained byte-for-byte; this candidate changes only exact-load adapters.
assert sum('/mods/'in n for n in b['minecraftLaunchPayloads'])==49
for row in seed['files']:
 if '/mods/'in row['packagePath']:assert b['minecraftLaunchPayloads'][row['packagePath']]=={k:row[k]for k in ['path','bytes','sha256']}
with zipfile.ZipFile(b['observerJar']['path'])as z:
 assert not any(n.startswith(('org/lwjgl/','enn.class'))for n in z.namelist())
for n in ['GraphicsHashes.java','GraphicsPatches.java','FramebufferGuard.java','GpuStorage.java','SodiumArena.java']:
 assert (Path(b['outputDirectory'])/'java-source'/n).read_bytes()==(HERE/'fabric'/n).read_bytes()
target.write_text(json.dumps(dict(schema=1,status='PC_failure_injection_pass_genuine_Sodium_segments_and_CPU_byte_stores_GL_boundary_simulated',build=bind(bp),outputDirectory=str(out),sources=[bind(HERE/'fabric'/n)for n in ['GraphicsPatches.java','GraphicsHashes.java','FramebufferGuard.java','GpuStorage.java','SodiumArena.java','GraphicsReference.java','GraphicsBoundaryReference.java']],commands=steps,unchangedSodiumJar=bind(jar),oldMeshBufferAndOffsetsRetainedOnFailure=True,framebufferReplacementValidatedBeforeDeletingOld=True,physicalGpuMemoryReductionMeasured=False,physicalPs4Verified=False,actualOpenGLPixelsTested=False,settingsAndRenderDistanceUnchanged=True),indent=2)+'\n');print(target)
