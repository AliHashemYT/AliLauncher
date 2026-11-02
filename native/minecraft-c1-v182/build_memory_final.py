"""Bounded immutable BlockState decode cache, Fabulous OOM guard and gameplay timing candidate 1.82 from the physically exercised 1.77 ELF/object graph."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,uuid,shlex
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def edit(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.82-v5.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.77-v1.json';base=json.loads(bp.read_text(encoding='utf-8'));before=Path(base['outputDirectory']);build=str(uuid.uuid4())
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 commands=[];sources=[];objects=dict(base['objects']);replacement={}
 ancestors=[base]+[json.loads((ROOT/'artifacts'/n).read_text(encoding='utf-8'))for n in ['minecraft-c1-build-1.75-v4.json','minecraft-c1-build-1.74-v1.json','minecraft-c1-build-1.73-v1.json','minecraft-c1-build-1.72-v2.json']]
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[x.replace('\\','/')for x in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==args;actual=[c[0],'@'+str(rsp)]
  p=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def template(name):
  for a in ancestors:
   for row in a['commands']:
    c=row['command']
    if '-c'in c and Path(c[c.index('-c')+1]).name==name:return list(c)
  raise AssertionError(name)
 def compile(source,key,c=None):
  c=list(c or template('main.c'));c[1:1]=['-I',str(out),'-I',str(HERE),'-I',str(ROOT/'native/minecraft-c1-v175'),'-I',str(ROOT/'native/minecraft-world-v1'),'-I',str(ROOT/'native/minecraft-interactive-v1'),'-I',str(ROOT/'native/minecraft-entry-probe-v2')]
  c[c.index('-c')+1]=str(source);obj=out/(key+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+key);sources.append(bind(source))
  if key in objects:replacement[objects[key]['path']]=str(obj)
  objects[key]=bind(obj)
 processp=ROOT/'artifacts/process-compat-1.79-v1.json';process=json.loads(processp.read_text(encoding='utf-8'));[checked(row['file']) for row in process['classes']]
 java=[]
 for row in base['javaSources']:
  origin=checked(row);changed=HERE/origin.name;dest=out/origin.name;dest.write_text(changed.read_text(encoding='utf-8'),encoding='utf-8');java.append(dest)
 for name in ['ChunkTimings.java','ChunkProfileLoader.java','GameplayPatches.java','TransitionHooks.java','HeapExperiment.java']:
  dest=out/name;dest.write_text((HERE/name).read_text(encoding='utf-8'),encoding='utf-8');java.append(dest)
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'));classes=out/'bridge-classes'
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-XDstringConcat=inline','-d',classes,*java],'compile-sparse-observer')
 game_classes=out/'game-compat-classes';palette_source=out/'PaletteCodecCache.java';palette_source.write_text((HERE/'PaletteCodecCache.java').read_text(encoding='utf-8'),encoding='utf-8')
 dfu=Path('D:/PS4-Java-Builds/minecraft-c1-package-1.80/run-20261022T193503000660Z/package/runtime/minecraft-libs/datafixerupper-6.0.8.jar')
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.base','-cp',dfu,'-XDstringConcat=inline','-d',game_classes,palette_source],'compile-palette-cache')
 compat=out/'ps4-gameplay-compat.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',compat,'-C',game_classes,'.'],'package-game-compat');compat_row=bind(compat)
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-observer');bridge=bind(jar)
 def transform(t):return t.replace(base['buildId'],build).replace('v177','v182').replace('1.77','1.82')
 for name in ['identity.h','minecraft_inputs.h','zero_probe_inputs.h','gpu_stb_core_inputs.h']:
  t=transform((before/name).read_text(encoding='utf-8'))
  if name=='minecraft_inputs.h':
   t=edit(t,str(base['observerJar']['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,base['observerJar']['sha256'],bridge['sha256'])
   extra='\n'.join('{"/app0/runtime/ps4-process-compat-classes/'+row['relative']+'",'+str(row['file']['bytes'])+'ULL,"'+row['file']['sha256']+'"},' for row in process['classes'])
   extra+='\n{\"/app0/runtime/ps4-gameplay-compat.jar\",'+str(compat_row['bytes'])+'ULL,\"'+compat_row['sha256']+'\"},'
   t=t.replace('static const McInput mc_inputs[]={','static const McInput mc_inputs[]={\n'+extra)
  (out/name).write_text(t,encoding='utf-8')
 header=out/'process_compat_inputs.h'
 header.write_text('struct Ps4JavaProcessPatchInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const Ps4JavaProcessPatchInput process_patch_inputs[]={\n'+'\n'.join('{"/app0/runtime/ps4-process-compat-classes/'+row['relative']+'",'+str(row['file']['bytes'])+'ULL,"'+row['file']['sha256']+'"},' for row in process['classes'])+'\n};\n',encoding='utf-8')
 for row in base['commands']:
  c=row['command']
  if '-c'not in c:continue
  keys=[k for k,v in objects.items()if v['path']==c[c.index('-o')+1]]
  if not keys:continue
  key=keys[0];origin=Path(c[c.index('-c')+1]);changed=HERE/origin.name
  source=changed if changed.is_file()and key in ['session','runtime_v2','frame_hooks','output_status','alloc_status','game_status','budget']else origin
  text=transform(source.read_text(encoding='utf-8'))
  if key=='zero_bootstrap_gpu':
   text=text.replace('/data/ps4java/performance-worlds/pregen-20261021t173123966252z/launch.properties','/data/ps4java/heap-experiments/heap2048-v182/launch.properties')
   text='#include "file_hash.hpp"\n#include <sys/stat.h>\n#include "process_compat_inputs.h"\n'+text
   text=edit(text,'    JavaVMOption options[]={','''    struct stat patch_directory={};
    if(stat("/app0/runtime/ps4-process-compat-classes",&patch_directory)||!S_ISDIR(patch_directory.st_mode))return r->code=EPROTO;
    for(const auto& patch:process_patch_inputs){
        uint64_t patch_bytes=0;
        if(ps4java_entry_file_hash(patch.path,patch.bytes,patch.sha256,&patch_bytes))return r->code=EPROTO;
    }
    char experiment_option[64];snprintf(experiment_option,sizeof(experiment_option),"-Dps4java.heap.probeMiB=%d",ps4java_runtime_heap_mib()>=2048?1664:0);
    char initial_option[64];snprintf(initial_option,sizeof(initial_option),"-Xms%dm",ps4java_runtime_initial_heap_mib());
    char gc_option[512];int gc_n=snprintf(gc_option,sizeof(gc_option),"-Xlog:gc=info:file=/data/ps4java/gpu-probe/v182-%llu-gc.log:uptimemillis,level,tags:filecount=0",ps4java_gpu_nio_run_id());
    if(gc_n<0||static_cast<size_t>(gc_n)>=sizeof(gc_option))return r->code=EOVERFLOW;
    JavaVMOption options[]={
        {experiment_option,nullptr},
        {const_cast<char*>("--patch-module=java.base=/app0/runtime/ps4-process-compat-classes"),nullptr},
        {gc_option,nullptr},
        {const_cast<char*>("--add-exports=java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED"),nullptr},
        {const_cast<char*>("--add-exports=java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED"),nullptr},
        {const_cast<char*>("-Dps4java.chunk.profile=true"),nullptr},
        {const_cast<char*>("-Dps4java.palette.cache=true"),nullptr},
        {const_cast<char*>("-Dps4java.ps4.graphics.policy=true"),nullptr},''')
   text=edit(text,'{const_cast<char*>("-Xms128m"),nullptr}','{initial_option,nullptr}')
  generated=out/source.name;generated.write_text(text,encoding='utf-8');compile(generated,key,c)
 for name in ['fps','render_sample']:compile(HERE/(name+'.c'),name,template('main.c'))

 for name in ['direct_heap','orbis_heap']:
  (out/(name+'.h')).write_bytes((HERE/(name+'.h')).read_bytes());compile(HERE/(name+'.cpp'),name,template(name+'.cpp'))
 compile(HERE/'video_trace_v3.c','video_trace',template('video_trace_v3.c'))
 compile(HERE/'memory_census.cpp','memory_census',template('orbis_heap.cpp'))
 # Add genuine pinned OpenJDK DatagramPacket.init and a guarded read-only CPU clock.
 packet=ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libnet/DatagramPacket.c'
 packet_source=out/'DatagramPacket.c';packet_source.write_text(packet.read_text(encoding='utf-8'),encoding='utf-8')
 (out/'java_net_DatagramPacket.h').write_text('#include <jni.h>\n',encoding='utf-8')
 nio=json.loads((ROOT/'artifacts/nio-tcp-build-v1.json').read_text(encoding='utf-8'))
 cc=list(next(r['command']for r in nio['commands']if '-c'in r['command']))
 compile(packet_source,'datagram_packet',cc)
 compile(HERE/'thread_clock.c','chunk_thread_clock',cc)
 compile(HERE/'transitions.c','transitions',cc)
 registry=checked(base['objects']['registry']);table=registry.with_suffix('.cpp')
 if not table.exists():table=before/'zero-builtin-table.cpp'
 original=table.read_text(encoding='utf-8')
 import re
 names=re.findall(r'\{"([^"]+)",',original)
 additions=['Java_java_net_DatagramPacket_init','Java_org_ps4java_launch_ChunkTimings_threadCpuNanos','Java_org_ps4java_launch_TransitionHooks_screenBegin','Java_org_ps4java_launch_TransitionHooks_screenAssigned','Java_org_ps4java_launch_TransitionHooks_screenEnd','Java_org_ps4java_launch_TransitionHooks_frameBegin','Java_org_ps4java_launch_TransitionHooks_frameEnd']
 assert not set(names)&set(additions)
 # Retain table format and every existing entry, sort again for its binary search.
 original=''.join('extern "C" void '+n+'(void);\n'for n in additions)+original
 rows=re.findall(r'^.*\{"([^"]+)",.*$',original,re.M)
 lines={n:next(line for line in original.splitlines()if '{"'+n+'",'in line)for n in rows}
 assert len(lines)==len(rows)
 sample=lines[rows[0]]
 for n in additions:lines[n]='  {"'+n+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+n+')},'
 old='\n'.join(lines[n]for n in rows)
 assert old in original
 original=original.replace(old,'\n'.join(lines[n]for n in sorted(lines)))
 registry_source=out/'zero-builtin-table.cpp';registry_source.write_text(original,encoding='utf-8')
 compile(registry_source,'registry',template('zero-builtin-table.cpp'))
 link=list(next(x['command']for x in base['commands']if '-pie'in x['command']))
 for old,new in replacement.items():assert link.count(old)==1,old;link[link.index(old)]=new
 link.insert(link.index(base['activeJvmArchive']['path']),objects['render_sample']['path'])
 for key in ['datagram_packet','chunk_thread_clock','transitions','memory_census']:link.insert(link.index(base['activeJvmArchive']['path']),objects[key]['path'])
 for symbol in ['_glfwInputKey','_glfwInputMouseClick','sceKernelAllocateDirectMemory','sceKernelAllocateMainDirectMemory','sceKernelReleaseDirectMemory','sceKernelMapDirectMemory','sceKernelMunmap']:assert '--wrap='+symbol not in link;link.insert(1,'--wrap='+symbol)
 assert not any('--wrap='+n in link for n in ['malloc','calloc','realloc','free','memalign'])
 elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-bundled-gameplay-link')
 for key in ['activeJvmArchive','audioOutArchive']:checked(base[key])
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-gameplay-compat.jar']=compat_row;payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 for row in process['classes']:payloads['runtime/ps4-process-compat-classes/'+row['relative']]=row['file']
 result=dict(base);result.update(appVersion='1.82',status='exact_2048MiB_heap_experiment_kernel_physical_census_console_pending',buildId=build,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources+[bind(__file__),bind(HERE/'runtime.h'),bind(HERE/'direct_heap.h'),bind(HERE/'orbis_heap.h')],commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,javaSources=[bind(p)for p in java]+[bind(palette_source)],minecraftLaunchPayloads=payloads,processCompatibilityBuild=bind(processp),initialHeapMiB=1024,defaultInitialHeapMiB=1024,initialHeapChoicesMiB=[128,512,768,1024],javaHeapMiB=2048,heapDefaultMiB=2048,heap2GiBVerified=False,consoleTested=False,performanceImprovementMeasured=False,physical1080VerifiedInBaseline=True,retainedDisplayFixConsoleTested=True,observerJarUnchanged=False,all568JvmArchiveMembersUnchanged=True,audioArchiveByteIdentical=True,globalAllocatorHooksEnabled=False,runtimeImageUnchanged=True,bootstrapPatchIsJar=False,requiresNativeBootstrapZip=False,bootstrapDirectoryReference=bind(ROOT/'artifacts/bootstrap-directory-reference-1.79-v1.json'),physical178Failure=bind(ROOT/'artifacts/minecraft-c1-1.78-outcome-v1.json'),originalSignedGameAndAssetsUnchanged=True,screenshotFixConsoleTested=True,paletteCacheJar=compat_row,heapExperimentProfile=bind(ROOT/'artifacts/heap2048-profile-1.82-v1.json'),heapLiveSetTargetMiB=1664,frameMethodRenamedForTiming=True,profileGameplayChunks=True,fabulousGraphicsGuard=True,chunkProfileEnabledDuringLoading=True,chunkAlgorithmsChanged=False,datagramPacketBindingAdded=True,consoleBaseline179Verified=True)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
