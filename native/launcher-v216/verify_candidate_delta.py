"""Bind the legacy route to delivered 2.15 without claiming a new PS4 pass."""
from common import ROOT,HERE,bind
from pathlib import Path
import json

bp=ROOT/'artifacts/native-launcher-build-2.16-v3.json';op=ROOT/'artifacts/native-launcher-build-2.15-v1.json'
target=ROOT/'artifacts/launcher-mesh-alignment-reference-2.16-v1.json';assert not target.exists()
b=json.loads(bp.read_text());old=json.loads(op.read_text());current=Path(b['outputDirectory']);before=Path(old['outputDirectory'])
links=lambda r:[x for x in next(c['command']for c in r['commands']if '-pie'in c['command'])if x.endswith('.a')]
demand=json.loads(Path(b['gpuDemandPolicy']['path']).read_text());platformPath=ROOT/'native/legacy-lwjgl2/platform-build.json';platform=json.loads(platformPath.read_text())
assert b['legacyPlatform']==bind(platformPath) and platform['changedArchiveMembers']==['orbis-15-platform.o']
assert b['gpuDemandPolicy']==old['gpuDemandPolicy'] and b['activeJvmArchive']==old['activeJvmArchive']
original=Path(platform['baselineArchive']['path']).resolve();replacement=Path(platform['archive']['path']).resolve()
oldlinks=list(map(lambda p:Path(p).resolve(),links(old)));newlinks=list(map(lambda p:Path(p).resolve(),links(b)))
assert oldlinks.count(original)==1
assert newlinks==[replacement if p==original else p for p in oldlinks]
for p in newlinks:assert p.exists()
assert bind(original)==platform['baselineArchive'] and bind(replacement)==platform['archive']
for n in ['MeshGrowth.java','SodiumArena.java']:assert (current/'java-source'/n).read_bytes()==(ROOT/'native/launcher-v208/fabric'/n).read_bytes()
changes=[];added=[]
for p in sorted((current/'java-source').glob('*.java')):
 oldp=before/'java-source'/p.name
 if not oldp.exists():added.append(p.name)
 elif p.read_bytes()!=oldp.read_bytes().replace(b'2.15',b'2.16').replace(b'v215',b'v216'):changes.append(p.name)
assert added==['Forge189Content.java','Legacy189Content.java','LegacyClassHeader.java','LegacyClassMapping.java','LegacyGame.java','LegacyLoader.java','LegacyNative.java'],added
assert changes==['RealMinecraftStart.java'],changes
prior=(before/'java-source/RealMinecraftStart.java').read_text().replace('2.15','2.16').replace('v215','v216')
actual=(current/'java-source/RealMinecraftStart.java').read_text()
anchor='    public static int run(String configuration,String log,boolean events)throws Throwable{'
wrappers='''    public static void legacyCheckpoint(int value){checkpoint(value);}
    public static int legacyTerminationSignal(){return terminationSignal();}
    public static AutoCloseable legacyGlProvider()throws ReflectiveOperationException{return openGlProvider(RealMinecraftStart.class.getClassLoader());}
    public static AutoCloseable legacyAudioProvider()throws ReflectiveOperationException{return openAudioProvider(RealMinecraftStart.class.getClassLoader());}
'''
old_dispatch='        try{return runInternal(configuration,log,events);}'
new_dispatch='        try{if(Boolean.getBoolean("ps4java.legacy189"))return LegacyGame.run(configuration,log,events);return runInternal(configuration,log,events);}'
assert prior.count(anchor)==1 and prior.count(old_dispatch)==1
assert actual==prior.replace(anchor,wrappers+anchor).replace(old_dispatch,new_dispatch),'Unexpected modern startup/body change'
marker='    private static int runInternal('
assert actual.split(marker,1)[1]==prior.split(marker,1)[1]
assert sorted(p.name for p in (before/'java-source').glob('*.java'))==sorted(p.name for p in (current/'java-source').glob('*.java')if p.name not in added)
compiled=[]
for n in ['MeshGrowth','SodiumArena','FramebufferGuard','ModCompatibility']:
 for p in (before/'classes/org/ps4java/launch').glob(n+'*.class'):
  q=current/'classes/org/ps4java/launch'/p.name;assert p.read_bytes()==q.read_bytes();compiled.append(bind(q))
native=[];frontendChanges=[]
for folder in ['core','auth','input']:
 for p in (HERE/folder).glob('*'):
  if p.suffix not in ['.cpp','.h']:continue
  prior=ROOT/'native/launcher-v215'/folder/p.name
  if not prior.exists():continue
  normalized=lambda q:q.read_bytes().replace(b'\r\n',b'\n')
  if normalized(p) not in [normalized(prior),normalized(prior).replace(b'2.15',b'2.16').replace(b'v215',b'v216')]:frontendChanges.append(folder+'/'+p.name)
  native.append(bind(p))
assert sorted(frontendChanges)==['core/catalog_ui.cpp','core/platform.cpp','core/platform.h','core/store.cpp','core/store.h','core/ui.cpp','core/ui_layout.cpp'],frontendChanges
assert (HERE/'memory_census.cpp').read_bytes()==(ROOT/'native/launcher-v215/memory_census.cpp').read_bytes()
gpath=ROOT/'artifacts/launcher-mesh-growth-reference-2.16-v1.json';g=json.loads(gpath.read_text());reproduction=next(c['log']for c in g['commands']if 'reproduce-207-and-verify'in c['log']['path'])
target.write_text(json.dumps(dict(schema=1,build=bind(bp),priorBuild=bind(op),growthReference=bind(gpath),meshHelpersByteIdenticalTo208=True,nativeArchivesOnlyLegacyGlfwChanged=True,legacyGlfwPlatform=bind(platformPath),modernGameBodyRetained=True,frontendFunctionalChanges=frontendChanges,gpuDemandPolicy=b['gpuDemandPolicy'],onlyRuntimeJavaBodyChangesBeyondVersionStrings=changes,addedLegacyJavaSources=added,source=bind(HERE/'fabric/MeshAlignmentReference.java'),reproductionLog=reproduction,unchangedCompiledHelpers=compiled,boundNativeFrontendSources=native,physicalPs4Verified=False),indent=2)+'\n');print(target)
