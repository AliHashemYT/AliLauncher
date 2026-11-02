from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import os,json,subprocess,zipfile,hashlib
bp=ROOT/'artifacts/native-launcher-build-2.27-v8.json';b=json.loads(bp.read_text());out=Path('G:/OrbisCraft-Builds/streaming-reference-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
target=ROOT/'artifacts/launcher-streaming-reference-2.27-v8.json';assert not target.exists()
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';classes=Path(b['outputDirectory'])/'classes';libraries=[p for p in Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries').rglob('*.jar')if '-natives-'not in p.name]
cp=os.pathsep.join(map(str,[classes,*libraries]));commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout.strip(),flush=True)
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'fabric/VanillaStreamingReference.java'],'compile-vanilla-extra-hook-reference')
signed=json.loads((ROOT/'artifacts/native-fabric-reference-1.86-v3.json').read_text())['signedOriginal']
run([jdk/'java.exe','-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.launch.VanillaStreamingReference',signed['path']],'verify-real-signed-vanilla-extra-classes')
cpath=ROOT/'artifacts/native-fabric-combined-reference-2.27-v8.json';c=json.loads(cpath.read_text());assert c['finalBuild']==bind(bp)
logs=''.join(Path(r['log']['path']).read_text(encoding='utf-8',errors='replace')for r in c['commands'])
assert 'PIPELINE_PROFILE_REFERENCE_PASS actualKnotClasses=17'in logs and 'STREAMING_REFERENCE_PASS'in logs and 'MESH_PRIORITY_REFERENCE_PASS actualSodiumConstructor=true actualTasksAndFutures=true emptySectionPriority=true'in logs
for name in ['StreamingPolicy','StreamingPatches','StreamingHashes','StreamTrace','PipelinePlans','VanillaPlans','ChunkTimings','ChunkProfileLoader','MeshWorkQueue','VanillaRenderPatches']:
 assert (Path(b['outputDirectory'])/'java-source'/(name+'.java')).read_bytes()==(HERE/'fabric'/(name+'.java')).read_bytes()
before=json.loads((ROOT/'artifacts/native-launcher-build-2.03-v6.json').read_text());assert b['activeJvmArchive']==before['activeJvmArchive'] and b['vmAlignmentPolicy']==before['vmAlignmentPolicy']
for marker in ['StreamingPolicy.configure(game);','StreamTrace.frameStart();','StreamTrace.frameStop();']:
 assert any(marker in Path(row['path']).read_text()for row in b['javaSources'])
def body(text,signature):
 start=text.index(signature);pos=text.index('{',start)+1;depth=1
 while depth:
  if text[pos]=='{':depth+=1
  elif text[pos]=='}':depth-=1
  pos+=1
 return text[start:pos]
assert body((HERE/'fabric/ModCompatibility.java').read_text(),'private static int batching(')==body((ROOT/'native/launcher-v203/fabric/ModCompatibility.java').read_text(),'private static int batching(')
assert (HERE/'fabric/OrbisControllerIdentity.java').read_text()==(ROOT/'native/launcher-v203/fabric/OrbisControllerIdentity.java').read_text()
assert (HERE/'fabric/ControlifyProfilePolicy.java').read_text()==(ROOT/'native/launcher-v200/fabric/ControlifyProfilePolicy.java').read_text()
prior=json.loads((ROOT/'artifacts/native-launcher-build-2.17-v2.json').read_text())
for cls in ['org/ps4java/fabric/ControlifyProfilePolicy.class','org/ps4java/launch/OrbisControllerIdentity.class']:
 assert (Path(b['outputDirectory'])/'classes'/cls).read_bytes()==(Path(prior['outputDirectory'])/'classes'/cls).read_bytes()
target.write_text(json.dumps(dict(schema=1,status='PC_genuine_Sodium_bounded_edit_admission_fair_queue_and_signed_Vanilla_nearby_async_pass_no_hardware_speed_claim',build=bind(bp),combined=bind(cpath),physicalBaseline=bind(ROOT/'artifacts/native-launcher-2.03-outcome-v1.json'),pipelinePlan=b['pipelineProfilePolicy'],logBatch=bind(ROOT/'artifacts/launcher-log-batch-reference-2.27-v8.json'),sources=[bind(HERE/'fabric'/n)for n in ['MeshWorkQueue.java','VanillaRenderPatches.java','StreamingReference.java','VanillaStreamingReference.java','StreamingPolicy.java','StreamingPatches.java','StreamingHashes.java','StreamTrace.java','PipelineProfile.java','VanillaPlans.java','ChunkTimings.java','ChunkProfileLoader.java']],commands=commands,driverArchiveAndVmPolicyUnchangedFrom203=False,radvArchiveAndVmPolicyUnchangedFrom203=False,vmAlignmentPolicyRetained=True,gpuPlacementPolicy=b['gpuPlacementPolicy'],zinkCachePolicy=b['zinkCachePolicy'],controllerFpsBatchingBodyUnchanged=True,ds4IdentityAndCalibrationSourceUnchanged=True,physicalPs4Tested=False,blockFreezeCausePreciselyMeasured=False,perChunkCameraVisibilityClaimed=False,performanceGainMeasured=False),indent=2)+'\n',encoding='utf-8');print(target)
