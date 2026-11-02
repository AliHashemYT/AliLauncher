"""Pin inline Fabric measurement points to exact private class bytes, without packaging game code."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile,re,hashlib
target=ROOT/'artifacts/launcher-pipeline-plan-2.06-v3.json';assert not target.exists()
base=json.loads((ROOT/'artifacts/native-launcher-build-2.02-v5.json').read_text());source=Path(base['outputDirectory'])/'java-source/ChunkProfileLoader.java';s=source.read_text()
seed=json.loads((ROOT/'artifacts/fabric-resource-pool-1.94-v1.json').read_text());fabric=Path(seed['packageRoot'])/'runtime/fabric'
ref=json.loads((ROOT/'artifacts/native-fabric-combined-reference-2.02-v7.json').read_text());client=next((Path(ref['outputDirectory'])/'fo-game/.fabric/remappedJars').rglob('client-intermediary.jar'))
with zipfile.ZipFile(fabric/'intermediary-1.20.1.jar')as z:tiny=z.read('mappings/mappings.tiny').decode().splitlines()
classes={};methods={}
for line in tiny:
 a=line.split('\t')
 if a[0]=='CLASS':classes[a[1]]=a[2]
 if a[0]=='METHOD':methods[(a[1],a[3],a[2])]=a[4]
def descriptor(x):return re.sub(r'L([^;]+);',lambda m:'L'+classes.get(m[1],m[1])+';',x)
entries=[]
with zipfile.ZipFile(client)as jar:
 for match in re.finditer(r'PLANS.put\("([^"]+)",new Plan\[\]\{(.*?)\}\);',s):
  owner=match[1]
  if owner not in ['ddy','dhn','aii','dey','dfe','dfd','dec','fmp$c$b','eim']:continue
  plans=[]
  for q in re.finditer(r'new Plan\((\d+),"([^"]+)","([^"]+)",(-?\d+)\)',match[2]):
   if int(q[1])==12:continue # Tight lighting runTasks remains uninstrumented.
   name=methods.get((owner,q[2],q[3]))
   if name is None:
    # Tiny omits some overriding declarations. Require a unique inherited signature mapping.
    candidates={v for (o,n,d),v in methods.items()if n==q[2]and d==q[3]};assert len(candidates)==1,(owner,q[2],q[3],candidates);name=candidates.pop()
   plans.append((int(q[1]),name,descriptor(q[3]),int(q[4])))
  if plans:
   name=classes[owner];entries.append((name,hashlib.sha256(jar.read(name+'.class')).hexdigest(),plans))
fo=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());mod=next((Path(fo['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8/mods').glob('sodium-fabric*'));pre='me/jellysquid/mods/sodium/client/'
with zipfile.ZipFile(mod)as jar:
 for name,plans in [(pre+'render/chunk/tasks/ChunkRenderRebuildTask',[(21,'performBuild','(L'+pre+'gl/compile/ChunkBuildContext;L'+pre+'util/task/CancellationSource;)L'+pre+'render/chunk/compile/ChunkBuildResult;',-1)]),(pre+'render/chunk/compile/ChunkBuilder',[(20,'schedule','(L'+pre+'render/chunk/tasks/ChunkRenderBuildTask;)Ljava/util/concurrent/CompletableFuture;',-1)]),(pre+'render/chunk/region/RenderRegionManager',[(22,'upload','(L'+pre+'gl/device/CommandList;Ljava/util/Iterator;)V',-1)])]:
  entries.append((name,hashlib.sha256(jar.read(name+'.class')).hexdigest(),plans))
text='package org.ps4java.launch;\nimport java.util.*;\n/** Exact intermediary/upstream class hashes; timing only, no embedded game code. */\npublic final class PipelinePlans {\n static Map<String,PipelineProfile.Entry> entries(){Map<String,PipelineProfile.Entry> values=new HashMap<>();\n'
for name,sha,plans in entries:
 text+='values.put('+json.dumps(name.replace('/','.'))+',new PipelineProfile.Entry("'+sha+'",new PipelineProfile.Plan[]{'+','.join('new PipelineProfile.Plan('+str(i)+','+json.dumps(n)+','+json.dumps(d)+','+str(a)+')'for i,n,d,a in plans)+'}));\n'
text+='return Collections.unmodifiableMap(values);}\n}\n'
p=HERE/'fabric/PipelinePlans.java';assert not p.exists();p.write_text(text,encoding='utf-8')
timing=Path(base['outputDirectory'])/'java-source/ChunkTimings.java';t=timing.read_text();t=t.replace('Class.forName("ddx",false,chunk.getClass().getClassLoader())','Class.forName(FabricNames.className("ddx"),false,chunk.getClass().getClassLoader())').replace('type.getMethod("j")','FabricNames.getMethod(type,"j")').replace('chunkType.getMethod("v")','FabricNames.getMethod(chunkType,"v")')
q=HERE/'fabric/ChunkTimings.java';assert not q.exists();q.write_text(t,encoding='utf-8')
target.write_text(json.dumps(dict(schema=1,source=bind(source),privateIntermediaryClient=bind(client),mapping=bind(fabric/'intermediary-1.20.1.jar'),sodium=bind(mod),plan=bind(p),observer=bind(q),upstreamObserver=bind(timing),entries=entries,methodBodiesOrTerrainAlgorithmsChanged=False,physicalPs4Verified=False),indent=2)+'\n',encoding='utf-8');print(target)
