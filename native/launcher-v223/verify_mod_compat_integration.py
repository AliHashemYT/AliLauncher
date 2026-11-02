from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile

bp=ROOT/'artifacts/native-launcher-build-2.23-v2.json';b=json.loads(bp.read_text());out=Path(b['outputDirectory'])
mp=ROOT/'artifacts/launcher-mod-compat-2.02-v1.json';m=json.loads(mp.read_text());gp=ROOT/'artifacts/launcher-gpu-va-2.02-v1.json';g=json.loads(gp.read_text());alignmentPath=ROOT/'artifacts/launcher-vm-align-2.03-v1.json';alignment=json.loads(alignmentPath.read_text());assert b['vmAlignmentPolicy']==bind(alignmentPath) and alignment['baselineArchive']==g['archive']
assert b['modCompatibilityPolicy']==bind(mp) and b['gpuVaPolicy']==bind(gp)
assert b['minecraftLaunchPayloads']['runtime/fabric/fabric-loader-0.16.14-orbis.3.jar']==m['derivedLoader']
assert not any('fabric-loader-'in n and 'orbis.3.jar'not in n for n in b['minecraftLaunchPayloads'])
placementPath=ROOT/'artifacts/launcher-gpu-placement-2.09-v2.json';placement=json.loads(placementPath.read_text());assert b['gpuPlacementPolicy']==bind(placementPath) and placement['baselineArchive']==alignment['archive']
demandPath=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';demand=json.loads(demandPath.read_text());assert b['gpuDemandPolicy']==bind(demandPath) and demand['baselineArchive']==json.loads((ROOT/'artifacts/launcher-gpu-demand-2.13-v1.json').read_text())['archive']
assert demand['archive']['sha256']in(out/'identity.h').read_text() and g['baselineArchive']['sha256']not in(out/'identity.h').read_text()
link=next(c['command']for c in b['commands']if '-pie'in c['command']);assert link.count(demand['archive']['path'])==1 and placement['archive']['path']not in link and alignment['archive']['path']not in link and g['baselineArchive']['path']not in link
bootstrap=(out/'zero_bootstrap_gpu.cpp').read_text()
for namespace in ['jdk.internal.org.objectweb.asm','jdk.internal.org.objectweb.asm.tree']:
 assert '--add-exports=java.base/'+namespace+'=ALL-UNNAMED'in bootstrap
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());modRows=[]
for row in pack['files']:
 if '/mods/'in row['packagePath']:
  assert b['minecraftLaunchPayloads'][row['packagePath']]=={k:row[k]for k in ['path','bytes','sha256']};modRows.append(row['packagePath'])
assert len(modRows)==49
for name in ['ModCompatibility.java','OrbisControllerIdentity.java','PipelineProfile.java','PipelinePlans.java','ThreadStageSpans.java','ChunkTimings.java','StreamingPolicy.java','StreamingPatches.java','StreamTrace.java','VanillaPlans.java','ChunkProfileLoader.java']:
 assert (out/'java-source'/name).read_bytes()==(HERE/'fabric'/name).read_bytes()
with zipfile.ZipFile(b['observerJar']['path']) as z:
 assert all('org/ps4java/launch/'+c+'.class'in z.namelist()for c in ['ModCompatibility','OrbisControllerIdentity','PipelineProfile','PipelinePlans','ThreadStageSpans','ChunkTimings'])
combined=ROOT/'artifacts/native-fabric-combined-reference-2.23-v2.json';c=json.loads(combined.read_text());assert c['finalBuild']==bind(bp)
logs=''.join(Path(r['log']['path']).read_text(errors='replace')for r in c['commands'])
for marker in ['ORBIS_MOD_COMPAT applied=immediatelyfast-public-api methods=2','ORBIS_MOD_COMPAT applied=orbis-ds4-platform-type methods=1','ORBIS_MOD_COMPAT applied=ds4-type-survives-without-usb-hid methods=1','matchedBatchPairs=10000','unknownHashUntouched=true','PIPELINE_PROFILE_REFERENCE_PASS actualKnotClasses=17','STREAMING_REFERENCE_PASS']:
 assert marker in logs
def method(text,signature):
 start=text.index(signature);brace=text.index('{',start);depth=1;end=brace+1
 while depth:
  if text[end]=='{':depth+=1
  elif text[end]=='}':depth-=1
  end+=1
 return text[start:end]
assert method((HERE/'fabric/ModCompatibility.java').read_text(),'private static int batching(')==method((ROOT/'native/launcher-v202/fabric/ModCompatibility.java').read_text(),'private static int batching(')
assert (HERE/'fabric/ControlifyProfilePolicy.java').read_text()==(ROOT/'native/launcher-v200/fabric/ControlifyProfilePolicy.java').read_text()
planPath=ROOT/'artifacts/launcher-pipeline-plan-2.23-v2.json';assert b['pipelineProfilePolicy']==bind(planPath)
plan=json.loads(planPath.read_text())
for key,name in [('plan','PipelinePlans.java'),('observer','ChunkTimings.java')]:
 assert bind(plan[key]['path'])==plan[key]
 assert plan[key]['sha256']==bind(HERE/'fabric'/name)['sha256'] and plan[key]['bytes']==bind(HERE/'fabric'/name)['bytes']
alignRefPath=ROOT/'artifacts/launcher-vm-align-reference-2.03-v1.json';alignRef=json.loads(alignRefPath.read_text());assert alignRef['policy']==bind(alignmentPath) and alignment['changedMembers']==['winsys_amdgpu_radv_amdgpu_bo.c.o'] and alignment['originalObjectReproducedByteIdentically']
target=ROOT/'artifacts/launcher-mod-compat-integration-2.23-v2.json';assert not target.exists()
prior=json.loads((ROOT/'artifacts/native-launcher-build-2.17-v2.json').read_text())
for cls in ['org/ps4java/fabric/ControlifyProfilePolicy.class','org/ps4java/launch/OrbisControllerIdentity.class']:
 assert (Path(b['outputDirectory'])/'classes'/cls).read_bytes()==(Path(prior['outputDirectory'])/'classes'/cls).read_bytes()
target.write_text(json.dumps(dict(schema=1,status='final_loader_DS4_constructor_alignment_and_inline_timing_PC_bound_not_physical_pass',build=bind(bp),modPolicy=bind(mp),gpuPolicy=bind(gp),vmAlignment=bind(alignmentPath),vmAlignmentReference=bind(alignRefPath),pipelinePlan=bind(planPath),gpuReference=bind(ROOT/'artifacts/launcher-gpu-va-reference-2.02-v1.json'),combinedReference=bind(combined),unchangedModPaths=modRows,finalDriverIdentityMatchesActualArchive=True,provenBatchingMethodSourceUnchanged=True,calibrationMigrationByteIdentical=True,physicalPs4Verified=False,controllerFpsImprovementMeasured=False,graphicsFaultFixedOnConsole=False),indent=2)+'\n',encoding='utf-8');print(target)
