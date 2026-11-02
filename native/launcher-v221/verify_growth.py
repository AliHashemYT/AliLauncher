from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,os,re

target=ROOT/'artifacts/launcher-mesh-growth-reference-2.21-v2.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.21-v2.json';b=json.loads(bp.read_text());gpath=ROOT/'artifacts/launcher-graphics-reference-2.21-v2.json';g=json.loads(gpath.read_text());assert g['build']==bind(bp)
out=Path('G:/OrbisCraft-Builds/growth-policy-reference-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
originalRun=next(c for c in g['commands']if 'org.ps4java.launch.GraphicsReference'in c['command']);cp=originalRun['command'][originalRun['command'].index('-cp')+1];jar=originalRun['command'][-1];jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'fabric/GrowthFallbackReference.java'],'compile-spare-allocation-fallback')
run([jdk/'java.exe','-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.launch.GrowthFallbackReference',jar],'genuine-arena-preferred-failure-minimum-retry')
run([jdk/'javac.exe','-proc:none','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-cp',cp,'-d',out/'classes',HERE/'fabric/MeshAlignmentReference.java'],'compile-real-renderer-address-regression')
old=json.loads((ROOT/'artifacts/native-launcher-build-2.07-v1.json').read_text())['observerJar']['path']
run([jdk/'java.exe','-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-cp',str(out/'classes')+os.pathsep+cp,'org.ps4java.launch.MeshAlignmentReference',jar,old],'reproduce-207-and-verify-aligned-real-vertex-and-index-arenas')
source=out/'cache.c';source.write_text('''#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "zink_idle_cache.h"
int main(void){assert(oc_zink_idle_cache_budget(0)==0);assert(oc_zink_idle_cache_budget(8)==1);assert(oc_zink_idle_cache_budget(128ull*1024*1024)==16ull*1024*1024);assert(oc_zink_idle_cache_budget(1024ull*1024*1024)==32ull*1024*1024);assert(oc_zink_idle_cache_budget(UINT64_MAX)==32ull*1024*1024);puts("ZINK_UNUSED_CACHE_POLICY_PASS liveGpuAllocationCap=false");return 0;}
''')
run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',HERE,source,'-o',out/'cache.exe'],'compile-unused-cache-policy-boundaries');run([out/'cache.exe'],'unused-cache-policy-integer-boundaries')
logs='\n'.join(Path(c['log']['path']).read_text()for c in g['commands']);line=next(s for s in logs.splitlines()if s.startswith('MESH_GROWTH_REPLAY_PASS'))
counts={k:int(v)for k,v in re.findall(r'(baselineAllocations|candidateAllocations|baselineCopyBytes|candidateCopyBytes|baselinePeakCpuStoreBytes|candidatePeakCpuStoreBytes)=(\d+)',line)}
assert counts['baselineAllocations']==253 and counts['candidateAllocations']<counts['baselineAllocations']
assert (HERE/'fabric/FramebufferGuard.java').read_bytes()==(ROOT/'native/launcher-v206/fabric/FramebufferGuard.java').read_bytes()
assert (HERE/'fabric/MeshGrowth.java').read_bytes()==(Path(b['outputDirectory'])/'java-source/MeshGrowth.java').read_bytes()
policyPath=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json';policy=json.loads(policyPath.read_text());assert b['zinkCachePolicy']==bind(policyPath) and policy['originalObjectReproducedByteIdentically'] and policy['changedMembers']==['zink_bo.c.o'] and not policy['liveResourceCapEnabled']
for r in policy['commands']:assert r['exitCode']==0
target.write_text(json.dumps(dict(schema=1,build=bind(bp),graphics=bind(gpath),nativePolicy=bind(policyPath),source=[bind(HERE/'fabric/MeshGrowth.java'),bind(HERE/'fabric/GrowthFallbackReference.java'),bind(HERE/'zink_idle_cache.h')],commands=commands,replay=counts,replayScope='same1024synthetic4096byteUploads_CPU_stores_genuineSodiumMethods_not_actualPS4route_orGPUtimings',physical206ResolutionAdapterByteIdentical=True,speculativePaddingFailureRetriesMinimum=True,physical207Verified=False,performanceGainOnConsoleClaimed=False),indent=2)+'\n');print(target)
