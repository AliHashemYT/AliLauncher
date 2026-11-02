"""World connection fix, bounded tracing, CPU experiment and memory telemetry."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.71-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.70-v1.json';base=json.loads(bp.read_text());previous=Path(base['outputDirectory']);out=Path('D:/PS4-Java-Builds/minecraft-c1-1.71')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);build=str(uuid.uuid4());commands=[];objects={};replacements={};sources=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,label,timeout=240):
  c=list(map(str,c));execution=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([s])for s in args)+'\n');assert shlex.split(rsp.read_text())==args;execution=[c[0],'@'+str(rsp)]
  p=subprocess.run(execution,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def template(name,report=base):return list(next(c['command']for c in report['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name==name))
 def compile(src,name,cmd):
  c=[s.replace(str(previous),str(out))for s in cmd];c[1:1]=['-I',str(out),'-I',str(ROOT/'native/openjdk')];c[c.index('-c')+1]=str(src);obj=out/(name+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+name);sources.append(bind(src));return bind(obj)
 pkg=json.loads((ROOT/'artifacts/gpu-java-package-1.64.json').read_text());libs=Path(pkg['outputDirectory'])/'package/runtime/minecraft-libs';cp=os.pathsep.join(str(p)for p in libs.glob('netty-*.jar'))
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());jmods=Path(image['outputDirectory'])/'jmods'
 def jar(name,java,classpath=None):
  classes=out/(name+'-classes');cmd=[JDK/'javac.exe','--system','none','--module-path',jmods,'--add-modules','java.management','-XDstringConcat=inline']
  if classpath:cmd+=['-cp',classpath]
  run(cmd+['-d',classes,*java],'javac-'+name);path=out/(name+'.jar');run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',path,'-C',classes,'.'],'jar-'+name);return bind(path)
 netty=jar('ps4-netty-world-probe',[HERE/'NettyWorldProbe.java'],cp)
 java=[]
 for row in base['javaSources']:
  p=Path(row['path']);t=p.read_text(encoding='utf-8');dest=out/p.name
  if p.name=='RealMinecraftStart.java':
   t=edit(t,'URL[] urls = new URL[count + 1];','URL[] urls = new URL[count + 2];\n        urls[count+1]=Path.of("/app0/runtime/ps4-netty-world-probe.jar").toUri().toURL();')
   t=edit(t,'            event("launch_inputs_opened", 1);','            event("launch_inputs_opened", 1);\n            try { CpuScaling.run(); } catch(java.util.concurrent.TimeoutException bounded){event("cpu_scaling_budget_exceeded_no_game_speed_claim",0);}\n            Class<?> nettyProbe=Class.forName("org.ps4java.launch.NettyWorldProbe",true,loader);\n            if(!Integer.valueOf(1).equals(nettyProbe.getMethod("run").invoke(null)))throw new IllegalStateException("Real Netty channel preflight failed");')
  if p.name=='WorldPerformanceObserver.java':
   t=t.replace('    private int samples;','    private int samples;\n    private String lastProgress="";')
   anchor='        if(now>=nextMetricNs) {'
   t=edit(t,anchor,'        String currentProgress=loading?progress(screen):"null";\n        if(loading&&!currentProgress.equals(lastProgress)){out.println("REAL_MINECRAFT_LOADING_PROGRESS {\\"elapsedMs\\":"+((now-startNs)/1_000_000L)+",\\"listener\\":"+currentProgress+"}");lastProgress=currentProgress;}\n'+anchor)
  dest.write_text(t,encoding='utf-8');java.append(dest)
 java.append(HERE/'CpuScaling.java');bridge=jar('ps4-real-minecraft-launch',java)
 # All baseline target Java/JNI bytes are retained; only the added observer
 # and original-Netty roundtrip fixture are new payloads.
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','minecraft_inputs.h'):
  t=(previous/name).read_text().replace(base['buildId'],build)
  if name=='minecraft_inputs.h':t=edit(t,str(base['observerJar']['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,base['observerJar']['sha256'],bridge['sha256'])
  (out/name).write_text(t)
 # Correct the old phase sampler's Zero-only prefix after the C1 rename.
 phase=(ROOT/'native/phase-trace-v1/phase_trace.c').read_text()
 phase=edit(phase,'    static const char prefix[] = "Zero VM phase ";','    const char *prefix="Zero VM phase ";\n    if(stage&&stage[0]==\'C\'&&stage[1]==\'1\')prefix="C1 VM phase ";\n    unsigned prefix_size=0;while(prefix[prefix_size])++prefix_size;')
 phase=phase.replace('sizeof(prefix) - 1','prefix_size');ph=out/'phase_trace.c';ph.write_text(phase)
 objects['phase_trace']=compile(ph,'phase_trace',template('main.c'))
 nativeperf=(ROOT/'native/native-performance-v164/performance.c').read_text().replace('affinity.cores<3?affinity.cores:3','affinity.cores<4?affinity.cores:4');perf=out/'performance.c';perf.write_text(nativeperf)
 objects['native_performance']=compile(perf,'native_performance',template('main.c'))
 # Full native binding surface used by NetUtil/DefaultChannelId. Unavailable
 # native enumeration raises SocketException, which Netty handles itself.
 backend=ROOT/'native/network-interface-v1/network_interface.cpp';objects['network_interface']=compile(backend,'network_interface',template('zero_bootstrap_gpu.cpp'))
 table_origin=Path('D:/PS4-Java-Builds/minecraft-world-session-1.63-worldio/run-20261021T103601073045Z/zero-builtin-table.cpp');text=table_origin.read_text();start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
 rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)};count=len(rows);assert count>4000
 names=re.findall(r'Java_java_net_NetworkInterface_\w+(?=\()',backend.read_text());names=sorted(set(names));assert len(names)==12 and not set(names)&rows.keys()
 declares=[]
 for i,name in enumerate(names):alias='netif_symbol_'+str(i);declares.append('extern "C" void '+alias+'(void) __asm__("'+name+'");');rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
 table=out/'zero-builtin-table.cpp';table.write_text(text[:start]+'\n'.join(declares)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n]for n in sorted(rows))+text[end:])
 # Use the exact historical registry compile contract, not an unrelated JNI
 # include set; find its command in the completed world-I/O build receipt.
 registry_reports=list((ROOT/'artifacts').glob('*1.63*json'));tablecmd=None
 for rp in registry_reports:
  rr=json.loads(rp.read_text())
  for c in rr.get('commands',[]):
   if '-c'in c['command']and c['command'][c['command'].index('-c')+1]==str(table_origin):tablecmd=c['command'];break
  if tablecmd:break
 assert tablecmd,'Exact registry compile template missing';objects['registry']=compile(table,'zero-builtin-table',tablecmd)
 for name in ('main.c','fault.c','zero_bootstrap_gpu.cpp','telemetry.c','codecache.cpp','game_status.cpp'):
  t=(previous/name).read_text().replace('v170','v171').replace('1.70','1.71').replace(base['buildId'],build)
  if name=='main.c':t='#include <stdio.h>\nextern void ps4java_budget_json(FILE*);\n'+t;t=t.replace('ps4java_native_performance_json(out);','ps4java_native_performance_json(out);ps4java_budget_json(out);')
  if name=='telemetry.c':t='#include <stdio.h>\nextern void ps4java_budget_json(FILE*);\n'+t;t=t.replace('ps4java_native_performance_json(file);','ps4java_native_performance_json(file);ps4java_budget_json(file);')
  if name=='zero_bootstrap_gpu.cpp':
   t='extern "C" int ps4java_experiment_processors(void);\nextern "C" unsigned ps4java_experiment_allowed_cores(void);\n'+t
   t=edit(t,'ps4java_performance_processor_count());','ps4java_experiment_processors());')
   t=edit(t,'    JavaVMOption options[]={','    char allowed_option[64];snprintf(allowed_option,sizeof(allowed_option),"-Dps4java.allowed.cores=%u",ps4java_experiment_allowed_cores());\n    JavaVMOption options[]={\n        {allowed_option,nullptr},')
   anchor='    if(ps4java_gpu_input_configure_orbis())'
   at=t.index(anchor);t=t[:at]+'    if(check_file("/app0/runtime/ps4-netty-world-probe.jar",'+str(netty['bytes'])+',"'+netty['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+t[at:]
  if name=='game_status.cpp':
   t=t.replace('#include "jni.h"','#include "jni.h"\n#include "memory/metaspaceUtils.hpp"\n#include "runtime/threadSMR.inline.hpp"')
   t=t.replace('char text[1024];','size_t stacks=0;unsigned thread_count=0;size_t meta_used=0,meta_committed=0,meta_reserved=0;\n  {ThreadInVMfromNative transition(thread);for(JavaThreadIteratorWithHandle it;JavaThread* t=it.next();){stacks+=t->stack_size();++thread_count;}meta_used=MetaspaceUtils::used_bytes();meta_committed=MetaspaceUtils::committed_bytes();meta_reserved=MetaspaceUtils::reserved_bytes();}\n  char text[2048];')
   t=t.replace('\\"countersAreApproximate\\":true}', '\\"countersAreApproximate\\":true,\\"javaThreadStackReservationsBytes\\":%llu,\\"javaThreadCount\\":%u,\\"metaspaceUsedBytes\\":%llu,\\"metaspaceCommittedBytes\\":%llu,\\"metaspaceReservedBytes\\":%llu}')
   t=edit(t,'(long long)compile_ms);','(long long)compile_ms,(unsigned long long)stacks,thread_count,(unsigned long long)meta_used,(unsigned long long)meta_committed,(unsigned long long)meta_reserved);')
  dest=out/name;dest.write_text(t);row=compile(dest,dest.stem,template(name));objects[name]=row
  key=name if name in base['objects']else Path(name).stem;prior=base['objects'].get(key,base.get('metadataObject')if name=='game_status.cpp'else None);assert prior,name;replacements[prior['path']]=row['path']
 # Same original registry and game-launch adapter, consuming updated hashes.
 cmd=template('session.cpp');objects['minecraft_session']=compile(ROOT/'native/minecraft-interactive-v1/session.cpp','minecraft_session',cmd);replacements[base['objects']['minecraft_session']['path']]=objects['minecraft_session']['path']
 objects['budget']=compile(HERE/'budget.cpp','budget',template('zero_bootstrap_gpu.cpp'))
 dispatch=out/'dispatch.cpp';dispatch.write_text((ROOT/'native/minecraft-c1-v170/dispatch.cpp').read_text().replace('v170','v171').replace('1.70','1.71'));objects['dispatch']=compile(dispatch,'dispatch',template('dispatch.cpp'));replacements[base['objects']['dispatch']['path']]=objects['dispatch']['path']
 link=list(next(c['command']for c in base['commands']if '-pie'in c['command']))
 oldphase=next(x for x in link if x.endswith('phase_trace.o'));oldperf=next(x for x in link if x.endswith('native_performance.o'));oldtable=next(x for x in link if x.endswith('zero-builtin-table.o'))
 replacements.update({oldphase:objects['phase_trace']['path'],oldperf:objects['native_performance']['path'],oldtable:objects['registry']['path']})
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 pos=link.index(base['activeJvmArchive']['path']);link[pos:pos]=[objects['network_interface']['path'],objects['budget']['path']]
 link=[s for s in link if not s.startswith('--Map=')];elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link+=['--Map='+str(out/'link.map')];run(link,'strict-world-netty-and-telemetry-link',600)
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge;payloads['runtime/ps4-netty-world-probe.jar']=netty
 result=dict(base);result.update(status='real_Minecraft_world_Netty_fix_bounded_trace_CPU4_memory_telemetry_console_pending',appVersion='1.71',buildId=build,outputDirectory=str(out),executable=bind(elf),objects=objects,baseline=bind(bp),minecraftLaunchPayloads=payloads,observerJar=bridge,javaSources=[bind(p)for p in java]+[bind(HERE/'NettyWorldProbe.java')],metadataSource=bind(out/'game_status.cpp'),metadataObject=objects['game_status.cpp'],sources=sources+[bind(__file__)],commands=commands,linkMap=bind(out/'link.map'),netInterfaceBindings=names,netInterfaceBindingCount=12,preservedNativeBindings=count,staticBindings=len(rows),cpuExperimentalMaximum=4,cpuAffinityChanged=False,heapMiBUnchanged=1024,workerScalingCounts=[3,4,5,6],workerScalingIsSynthetic=True,heapIncreaseEnabled=False,traceRecognizesC1Prefix=True,originalGameSignedJarChanged=False,minecraftPerformanceImprovementMeasured=False,consoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
