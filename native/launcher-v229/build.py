"""Compile additive launcher over the immutable physical1.83/launcher1.85 engine."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,subprocess,shlex,uuid,zipfile,sys
from common import ROOT,HERE,LLVM,bind
sys.path.insert(0,str(HERE/'fabric'));import patch_recipe
def main():
 revision=sys.argv[1]if len(sys.argv)>1 else 'v1';assert re.fullmatch('v[0-9]+',revision);target=ROOT/('artifacts/native-launcher-build-2.27-'+revision+'.json');assert not target.exists()
 bp=ROOT/'artifacts/native-launcher-build-1.85-v4.json';base=json.loads(bp.read_text());before=Path(base['outputDirectory'])
 seed=json.loads((ROOT/'artifacts/launcher-mod-compat-2.02-v1.json').read_text());fabric=Path(seed['packageRoot'])/'runtime/fabric'
 out=Path('G:/OrbisCraft-Builds/native-launcher-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 modulepath=json.loads((ROOT/'artifacts/launcher-modulepath-1.95-v1.json').read_text())
 headlessPath=ROOT/'artifacts/launcher-headless-color-2.01-v1.json';headless=json.loads(headlessPath.read_text());assert all(bind(row['path'])==row for row in headless['payloads'].values())
 archivePool=json.loads((ROOT/'artifacts/launcher-archive-pool-1.99-v2.json').read_text());assert all(bind(p['path'])==p for p in archivePool['payloads'].values())
 fsPolicy=json.loads((ROOT/'artifacts/launcher-fs-copy-1.98-v1.json').read_text());assert bind(fsPolicy['archive']['path'])==fsPolicy['archive']
 vmPolicy=json.loads((ROOT/'artifacts/launcher-vm-policy-1.97-v1.json').read_text());assert bind(vmPolicy['activeJvmArchive']['path'])==vmPolicy['activeJvmArchive']
 imageRow=modulepath['bootImage'];assert bind(imageRow['path'])==imageRow
 legacyPath=ROOT/'artifacts/launcher-legacy-payloads-2.27-v8.json';legacy=json.loads(legacyPath.read_text());assert all(bind(r['path'])==r for r in legacy['payloads'].values())
 identity=str(uuid.uuid4());commands=[];objects=dict(base['objects']);sources=[];replace={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 def transform(t):return re.sub(r'(?<![\d.])1\.85(?![\d.])','2.27',t).replace(base['buildId'],identity).replace('v185-','v227-').replace('"v185"','"v227"')
 js=out/'java-source';js.mkdir()
 for row in base['javaSources']:
  p=Path(row['path']);assert bind(p)==row;t=patch_recipe.adapt(p.name,p.read_text())
  if p.name=='RealMinecraftStart.java':
   t=t.replace('        int seconds = Integer.parseInt(required(p, "deadline.seconds"));','        StreamingPolicy.configure(game);\n        int seconds = Integer.parseInt(required(p, "deadline.seconds"));')
   t=t.replace('if (!required(p, "mode").equals("official-demo") || !required(p, "version").equals("1.20.1"))','if (!required(p, "version").equals("1.20.1"))').replace('Explicit official 1.20.1 demo required','Validated native 1.20.1 installation required')
   t=t.replace('        int seconds = Integer.parseInt(required(p, "deadline.seconds"));','        InstanceSelection.fabric(p);\n        int seconds = Integer.parseInt(required(p, "deadline.seconds"));')
   t=t.replace('        Path file = Path.of(configuration).toRealPath();','        org.ps4java.services.TrustedHttps.configure();\n        org.ps4java.services.OfficialGameInstall.verify(Path.of("/data/ps4java/launcher/v1"));\n        Path file = Path.of(configuration).toRealPath();')
   needle='        PrintStream savedOut = System.out, savedErr = System.err;'
   t=t.replace(needle,'        org.ps4java.auth.LaunchIdentity identity=org.ps4java.auth.LauncherAccount.game(InstanceSelection.demo());\n'+needle)
   needle='            boolean fabric = "fabric".equals(System.getProperty("ps4java.instance.loader","vanilla"));'
   t=t.replace(needle,'            arguments=identity.arguments(arguments);\n            System.setOut(identity.guarded(output));System.setErr(identity.guarded(output));\n            System.out.println("ORBIS_ACCOUNT_MODE "+identity.gameMode()+" ownershipVerified="+identity.ownershipVerified());\n'+needle)
   t=t.replace('event("official_main_invoked_demo_no_credentials",2);','event(identity.ownershipVerified()?"official_main_invoked_verified_ownership":"official_main_invoked_official_demo",2);')
   t=t.replace('            System.setOut(savedOut); System.setErr(savedErr);','            System.setOut(savedOut); System.setErr(savedErr);identity.close();')
   t=t.replace('    public static int run(String configuration, String log, boolean events) throws Throwable {','    public static int run(String configuration,String log,boolean events)throws Throwable{\n        try{return runInternal(configuration,log,events);}catch(Throwable failure){org.ps4java.auth.LauncherAccount.logFailure(failure,log+".startup-failure");throw failure;}\n    }\n    private static int runInternal(String configuration, String log, boolean events) throws Throwable {')
   # Fabric initializes logging during Knot.init; configure it BEFORE entering Knot.
   marker='            boolean fabric = "fabric".equals(System.getProperty("ps4java.instance.loader","vanilla"));'
   t=t.replace(marker,'            System.setProperty("log4j.configurationFile", Path.of(required(p,"log4j.configuration")).toUri().toString());\n'+marker)
   # Include boot failures outside the actual Main invocation in the per-instance guarded log.
   marker='        } finally {\n            Thread.currentThread().setContextClassLoader(savedLoader);'
   t=t.replace(marker,'        } catch(Throwable failure){\n            try(PrintStream error=new PrintStream(InstanceSelection.output(log+".failure",game),true,StandardCharsets.UTF_8)){failure.printStackTrace(identity.guarded(error));}\n            throw failure;\n'+marker)

  if p.name=='TransitionHooks.java':
   t=t.replace('public static void frameStart(){','public static void frameStart(){try{StreamTrace.frameStart();}catch(Throwable ignored){}')
   t=t.replace('public static void frameStop(){','public static void frameStop(){try{StreamTrace.frameStop();}catch(Throwable ignored){}')
  if p.name=='C1GameTelemetry.java':
   t=t.replace('private static native String snapshot(Class<?> minecraftClass);','private static native String snapshot(Class<?> minecraftClass,String actualMethod);')
   t=t.replace('return snapshot(minecraftClass);','return snapshot(minecraftClass,FabricNames.enabled()?FabricNames.methodName("enn","f","(Z)V"):"orbiscraft$frame$f");')
  if p.name=='RealMinecraftStart.java':
   t=t.replace('    public static int run(String configuration,String log,boolean events)throws Throwable{','    public static void legacyCheckpoint(int value){checkpoint(value);}\n    public static int legacyTerminationSignal(){return terminationSignal();}\n    public static AutoCloseable legacyGlProvider()throws ReflectiveOperationException{return openGlProvider(RealMinecraftStart.class.getClassLoader());}\n    public static AutoCloseable legacyAudioProvider()throws ReflectiveOperationException{return openAudioProvider(RealMinecraftStart.class.getClassLoader());}\n    public static int run(String configuration,String log,boolean events)throws Throwable{')
   t=t.replace('try{return runInternal(configuration,log,events);}','try{if(Boolean.getBoolean("ps4java.legacy189"))return LegacyGame.run(configuration,log,events);return runInternal(configuration,log,events);}')
  (js/p.name).write_text(t)
 (js/'InstanceSelection.java').write_bytes((HERE/'core/InstanceSelection.java').read_bytes())
 (js/'FileBudget.java').write_bytes((HERE/'core/FileBudget.java').read_bytes())
 (js/'ModResourceRoots.java').write_bytes((HERE/'core/ModResourceRoots.java').read_bytes())
 extra=[*[HERE/'fabric'/n for n in ['UploadRingPolicy.java','ScreenshotPolicy.java','MeshGrowth.java','GraphicsHashes.java','GraphicsPatches.java','FramebufferGuard.java','GpuStorage.java','SodiumArena.java']],HERE/'fabric/MeshWorkQueue.java',HERE/'fabric/VanillaRenderPatches.java',HERE/'fabric/ChunkProfileLoader.java',HERE/'fabric/VanillaPlans.java',HERE/'fabric/StreamTrace.java',HERE/'fabric/StreamingPolicy.java',HERE/'fabric/StreamingPatches.java',HERE/'fabric/StreamingHashes.java',HERE/'fabric/ThreadStageSpans.java',HERE/'fabric/PipelineProfile.java',HERE/'fabric/PipelinePlans.java',HERE/'fabric/ChunkTimings.java',HERE/'fabric/ModCompatibility.java',HERE/'fabric/OrbisControllerIdentity.java',HERE/'fabric/ControllerInventory.java',HERE/'fabric/ControlifyProfilePolicy.java',HERE/'fabric/FabricBoot.java',HERE/'fabric/FabricNames.java',HERE/'fabric/FabricEvents.java',HERE/'services/Json.java',HERE/'services/LauncherServicesWorker.java',HERE/'services/TrustedHttps.java',HERE/'services/OfficialGameInstall.java',HERE/'services/NetworkDiagnostics.java',HERE/'fabric/PreparePatchedClient.java',HERE/'fabric/InlineFabricHooks.java']+[p for p in (HERE/'auth').glob('*.java')if not p.name.endswith('Reference.java')]
 for p in extra:(js/p.name).write_bytes(p.read_bytes())
 for p in [ROOT/'native/legacy189/Legacy189Content.java',ROOT/'native/forge189/Forge189Content.java',*[ROOT/'native/legacy-runtime-v227'/n for n in ['LegacyFailureDiagnostics.java','LegacyOptiFine.java','LegacyOptiFineImages.java','LegacyOptiFinePatches.java','LegacyResolution.java','LegacyGame.java','LegacyLoader.java','LegacyClassMapping.java','LegacyForgePatches.java','LegacyForgeFields.java','LegacyForgeImages.java','LegacyForgeShutdown.java','WasFinalHolder.java','LegacyJoypad.java','LegacyNative.java','LegacyLogging.java','LegacyRepairs.java','LegacyShutdown.java','LegacyRenderSettings.java','LegacyTrace.java','LegacyDiagnostics.java','LegacyServerWork.java','LegacyServerPatches.java','LegacyTickIndex.java']]]:(js/p.name).write_bytes(p.read_bytes())
 for p in (ROOT/'native/legacy-runtime-v227/clipboard').glob('*.java'):(js/p.name).write_bytes(p.read_bytes())
 for p in (ROOT/'native/legacy-runtime-v227/headless').glob('*.java'):(js/p.name).write_bytes(p.read_bytes())
 if (ROOT/'native/forge189/LegacyClassHeader.java').is_file():(js/'LegacyClassHeader.java').write_bytes((ROOT/'native/forge189/LegacyClassHeader.java').read_bytes())
 JDK=ROOT/'.deps/jdk-17.0.16+8/bin';image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());classes=out/'classes'
 referenceLibraries=Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries')
 cp=os.pathsep.join([*(str(p)for p in fabric.glob('*.jar')if not p.name.startswith('minecraft-')),*(str(p)for p in referenceLibraries.rglob('*.jar')if '-natives-'not in p.name)])
 cp+=os.pathsep+os.pathsep.join(str(r['path'])for n,r in legacy['payloads'].items()if n.endswith('-backend.jar'))
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management,java.desktop','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-proc:none','-cp',cp,'-XDstringConcat=inline','-d',classes,*js.glob('*.java')],'compile-full-game-fabric-auth-services-bridge')
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-10-23T00:00:00Z','--file',jar,'-C',classes,'.'],'package-bridge');bridge=bind(jar)
 for h in before.glob('*.h'):
  t=transform(h.read_text())
  if h.name=='zero_probe_inputs.h':
   t=re.sub(r'(#define PS4JAVA_ZERO_IMAGE_BYTES )\d+ULL',lambda m:m[1]+str(imageRow['bytes'])+'ULL',t);t=re.sub(r'(#define PS4JAVA_ZERO_IMAGE_SHA256 )"[0-9a-f]+"',lambda m:m[1]+'"'+imageRow['sha256']+'"',t)
  if h.name=='minecraft_inputs.h':t=t.replace(str(base['observerJar']['bytes'])+'ULL,"'+base['observerJar']['sha256']+'"',str(bridge['bytes'])+'ULL,"'+bridge['sha256']+'"')
  if h.name=='minecraft_inputs.h':
   t='\n'.join(line for line in t.splitlines() if not line.startswith(('{"/data/','{PS4JAVA_MC_CONFIG_PATH,')) and not line.startswith('{"/app0/runtime/minecraft-libs/authlib-'))+'\n'
  if h.name=='identity.h':
   cache=json.loads((ROOT/'artifacts/launcher-zink-cache-2.07-v1.json').read_text());t=t.replace('b47ce0a06d7674763f94ba06239fc52cd8e37b8e460f75e7a55ed872ac1630f2',cache['eglArchiveSetSha256'])
   gpu=json.loads((ROOT/'artifacts/launcher-gpu-va-2.02-v1.json').read_text());assert gpu['baselineArchive']['sha256']in t;t=t.replace(gpu['baselineArchive']['sha256'],json.loads((ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json').read_text())['archive']['sha256'])
  if h.name=='launch_profile.h':t=t.replace('/data/ps4java/heap-experiments/heap2048-v182/launch.properties','/data/ps4java/launcher/v1/shared/1.20.1/launch.properties')

  (out/h.name).write_text(t)
 for step in base['commands']:
  c=list(step['command'])
  if '-c'not in c or any('launcher-v185' in x for x in c if x.endswith('.cpp')):continue
  origin=Path(c[c.index('-c')+1]);old=c[c.index('-o')+1];key=next(k for k,v in base['objects'].items()if v['path']==old)
  source=out/origin.name;t=transform(origin.read_text())
  if key=='zero_bootstrap_gpu':
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":"-Dps4java.headlessColor.enabled=false"),nullptr},')
   t=t.replace('{const_cast<char*>("-XX:CompressedClassSpaceSize=16m"),nullptr},{const_cast<char*>("-XX:MaxMetaspaceSize=128m"),nullptr}', '{const_cast<char*>(orbiscraft_selected_fabric()?"-XX:CompressedClassSpaceSize=64m":"-XX:CompressedClassSpaceSize=16m"),nullptr},{const_cast<char*>(orbiscraft_selected_fabric()?"-XX:MaxMetaspaceSize=192m":"-XX:MaxMetaspaceSize=128m"),nullptr}')
   t=t.replace('--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs,jdk.crypto.ec','--add-modules=jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs,jdk.crypto.ec,java.sql,java.naming,jdk.naming.dns,java.compiler,java.net.http')
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.base=/app0/runtime/ps4-process-compat-classes:/app0/runtime/ps4-zipfile-pool-classes":"--patch-module=java.base=/app0/runtime/ps4-process-compat-classes"),nullptr},\n        {const_cast<char*>(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"-Dps4java.zipfile.pool.enabled=true":"-Dps4java.zipfile.pool.enabled=false"),nullptr},\n        {const_cast<char*>("--add-opens=java.base/java.util.zip=ALL-UNNAMED"),nullptr},')
   # The existing engine's java.base process patch is merged, not supplied twice.
   t=t.replace('        {const_cast<char*>("--patch-module=java.base=/app0/runtime/ps4-process-compat-classes"),nullptr},','')
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>("-Dps4java.dns.server=192.168.1.1"),nullptr},')
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>("--module-path=/app0/runtime/launcher-modules"),nullptr},')

   # The linked OpenOrbis getcwd is an ENOSYS stub. Java gets an explicit
   # prevalidated absolute anchor; do not call getcwd/chdir or fake OS success.
   config='Ps4jvmPropertiesConfig config={"/app0/runtime","/data/ps4java","/data/ps4java","PS4JavaTest","en",nullptr};'
   assert t.count(config)==1;t=t.replace(config,'Ps4jvmPropertiesConfig config={"/app0/runtime","/data/ps4java",orbiscraft_java_directory(),"PS4JavaTest","en",nullptr};')
   t=t.replace('    JavaVMOption options[]={','    char cwd_option[512];int cwd_length=snprintf(cwd_option,sizeof(cwd_option),"-Duser.dir=%s",orbiscraft_java_directory());if(cwd_length<0||static_cast<size_t>(cwd_length)>=sizeof(cwd_option))return r->code=EOVERFLOW;mark("Explicit Java directory policy configured");\n    JavaVMOption options[]={')
   t=t.replace('{const_cast<char*>("-Duser.dir=/app0/runtime"),nullptr}','{cwd_option,nullptr}')
   anchor='    r->attempted=1;ps4java_startup_marker("JNI_CreateJavaVM_begin");'
   t=t.replace(anchor,'    {int file_limit=orbiscraft_files_prepare();char message[96];snprintf(message,sizeof(message),"File descriptor policy result %d",file_limit);mark(message); }\n'+anchor)
   marker='    r->create_returned=1;'
   assert t.count(marker)==1;t=t.replace(marker,marker+'\n    if(!r->create_code){r->code=orbiscraft_files_register(env);if(r->code)return r->code; r->code=orbiscraft_copy_register(env);if(r->code)return r->code;mark("UnixCopyFile transfer native registered");}')

   t='#include "copy_file.h"\n#include "platform.h"\n#include "directory_policy.h"\n#include "file_budget.h"\n#include "services.h"\n#include "native_ui.h"\n#include "handoff.h"\n#include "app_dns.h"\n'+t
   # Keep authentication, installer and Vanilla on their original ZipFS classes.
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=jdk.zipfs=/app0/runtime/ps4-zipfs-pool-classes":"-Dps4java.zipfs.pool.enabled=false"),nullptr},')
   libs=':'.join('/app0/runtime/fabric/'+p.name for p in fabric.glob('*.jar')if not p.name.startswith('minecraft-'))
   t=t.replace('    JavaVMOption options[]={','    char fatal_option[256];snprintf(fatal_option,sizeof(fatal_option),"-XX:ErrorFile=/data/ps4java/gpu-probe/v227-%llu-hs_err.log",ps4java_gpu_nio_run_id());\n    JavaVMOption options[]={')
   t=t.replace('{const_cast<char*>("-XX:ErrorFile=/data/ps4java/gpu-probe/hs_err_gpu1.82.log"),nullptr}','{fatal_option,nullptr}')
   t=t.replace('-Djava.class.path=/app0/runtime/','-Djava.class.path='+libs+':/app0/runtime/',1)
   # Fresh game processes do not inherit the service JVM's application DNS override.
   original='Ps4NetSetup net; r->code=ps4java_net_acquire(net,stage);ps4java_net_release(net,stage);'
   assert t.count(original)==1;t=t.replace(original,'Ps4NetSetup net; r->code=ps4java_net_acquire(net,stage);if(!r->code){int dns=ps4java_dns_configure("192.168.1.1",nullptr,stage);if(dns&&dns!=EALREADY)r->code=dns;}ps4java_net_release(net,stage);')
   t=t.replace('    if(r->configuration_code)return r->code=r->configuration_code;', '    {char message[96];snprintf(message,sizeof(message),"Runtime image configuration result %d",r->configuration_code);mark(message);}'+'\n'+'    if(r->configuration_code)return r->code=r->configuration_code;')
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>(orbiscraft_selected_legacy189()?"-Dps4java.legacy189=true":"-Dps4java.legacy189=false"),nullptr},')
   t=t.replace('    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>(orbiscraft_selected_forge189()?"--add-opens=java.base/java.net=ALL-UNNAMED":"-Dps4java.forgeReflection.enabled=false"),nullptr},')
   t=t.replace('-Djava.class.path=','-Djava.class.path=/app0/runtime/legacy189/platform-backend.jar:/app0/runtime/legacy189/gl-backend.jar:/app0/runtime/legacy189/supplement-backend.jar:/app0/runtime/legacy189/controller-backend.jar:')
   t=t.replace('orbiscraft_selected_fabric()?"-XX:','(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())?"-XX:')
   t=t.replace('!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.desktop','!orbiscraft_services_mode()&&(orbiscraft_selected_fabric()||orbiscraft_selected_legacy189())?"--patch-module=java.desktop')
   t=t.replace('!orbiscraft_services_mode()&&(orbiscraft_selected_fabric()||orbiscraft_selected_legacy189())?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":"-Dps4java.headlessColor.enabled=false"','!orbiscraft_services_mode()&&orbiscraft_selected_legacy189()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes:/app0/runtime/legacy189/headless-geometry":!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":"-Dps4java.headlessColor.enabled=false"')
   t='#include <jni.h>\nextern "C" int orbiscraft_legacy189_register(JNIEnv*);\n'+t
   checks='    mark("External source module and loader-policy SHA256");\n'
   for packagePath,row in legacy['payloads'].items():
    checks+='    if(orbiscraft_selected_legacy189()&&check_file("/app0/'+packagePath+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
   for packagePath,row in seed['payloads'].items():
    checks+='    if(check_file("/app0/'+packagePath+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
   checks+='    if(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()){\n'
   for packagePath,row in archivePool['payloads'].items():
    checks+='    if(check_file("/app0/'+packagePath+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
   checks+='    }\n'
   checks+='    if(!orbiscraft_services_mode()&&orbiscraft_selected_fabric()){\n'
   for packagePath,row in headless['payloads'].items():
    checks+='    if(check_file("/app0/'+packagePath+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
   checks+='    }\n'
   for packagePath,row in modulepath['payloads'].items():
    checks+='    if(check_file("/app0/'+packagePath+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'
   anchor='    r->attempted=1;ps4java_startup_marker("JNI_CreateJavaVM_begin");';assert t.count(anchor)==1;t=t.replace(anchor,checks+anchor)
   needle='    r->code=ps4java_c1_game_preflight(env,stage);'
   assert t.count(needle)==1;t=t.replace(needle,'    if(orbiscraft_services_mode()){Ps4NetSetup net;r->code=ps4java_net_acquire(net,stage);if(!r->code){int dns=ps4java_dns_configure("192.168.1.1",nullptr,stage);if(dns&&dns!=EALREADY)r->code=dns;}if(!r->code)r->code=orbiscraft_services_loop(env);ps4java_net_release(net,stage);r->destroy_attempted=1;r->destroy_code=vm->DestroyJavaVM();r->destroy_returned=1;ps4java_c1_output_close();return r->code;}\n    r->code=orbiscraft_handoff_register(env);if(r->code)return r->code;\n    if(orbiscraft_selected_legacy189()){r->code=orbiscraft_legacy189_register(env);if(r->code)return r->code;}\n'+needle)
   # A service JVM must start on a fresh install before any Minecraft content exists.
   t='\n'.join(line for line in t.splitlines() if not line.strip().startswith(('if(check_file("/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar",','if(check_file("/app0/runtime/minecraft-libs/authlib-')))+'\n'
  if key=='session':
   t='#include "handoff.h"\n'+t
   t=t.replace('\\"demo\\":true,\\"authenticated\\":false','\\"demo\\":%s,\\"authenticated\\":%s')
   t=t.replace('state.video_errors,state.exception);','state.video_errors,state.exception,orbiscraft_account_verified()?"false":"true",orbiscraft_account_verified()?"true":"false");')
  if key=='game_status':
   t=t.replace('snapshot(JNIEnv* env,jclass,jclass minecraft)', 'snapshot(JNIEnv* env,jclass,jclass minecraft,jstring actualMethod)')
   t=t.replace('jmethodID id=env->GetMethodID(minecraft,"orbiscraft$frame$f","(Z)V");','const char* method=actualMethod?env->GetStringUTFChars(actualMethod,nullptr):nullptr;if(!method)return nullptr;\n  jmethodID id=env->GetMethodID(minecraft,method,"(Z)V");env->ReleaseStringUTFChars(actualMethod,method);')
   t=t.replace('(Ljava/lang/Class;)Ljava/lang/String;','(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/String;')
   t=t.replace('enn.orbiscraft$frame$f(Z)V','actual_frame_method(Z)V')
   t=t.replace('size_t meta_used=0,meta_committed=0,meta_reserved=0;', 'size_t meta_used=0,meta_committed=0,meta_reserved=0,class_used=0,class_committed=0,class_reserved=0;')
   t=t.replace('meta_reserved=MetaspaceUtils::reserved_bytes();}', 'meta_reserved=MetaspaceUtils::reserved_bytes();class_used=MetaspaceUtils::used_bytes(Metaspace::ClassType);class_committed=MetaspaceUtils::committed_bytes(Metaspace::ClassType);class_reserved=MetaspaceUtils::reserved_bytes(Metaspace::ClassType);}')
   t=t.replace('\\"hotspotMaxHeapSizeBytes\\":%llu', '\\"compressedClassUsedBytes\\":%llu,\\"compressedClassCommittedBytes\\":%llu,\\"compressedClassReservedBytes\\":%llu,\\"compressedClassLimitBytes\\":%llu,\\"metaspaceLimitBytes\\":%llu,\\"hotspotMaxHeapSizeBytes\\":%llu')
   t=t.replace('(unsigned long long)MaxHeapSize,(unsigned long long)InitialHeapSize)', '(unsigned long long)class_used,(unsigned long long)class_committed,(unsigned long long)class_reserved,(unsigned long long)CompressedClassSpaceSize,(unsigned long long)MaxMetaspaceSize,(unsigned long long)MaxHeapSize,(unsigned long long)InitialHeapSize)')

  if key=='budget':
   t='#include "platform.h"\n#include "metadata_policy.h"\n'+t
   t=t.replace('want)+64+398+256', 'want)+64+398+256+lc_metadata_allowance_mib(orbiscraft_selected_fabric())')
   t=t.replace('\\"metaspaceLimitMiB\\":128', '\\"metaspaceLimitMiB\\":%u,\\"compressedClassLimitMiB\\":%u,\\"extraMetadataAdmissionMiB\\":%u')
   t=t.replace('heap,heap_gate,ps4java_shutdown_signal()', 'heap,heap_gate,lc_metaspace_mib(orbiscraft_selected_fabric()),lc_class_space_mib(orbiscraft_selected_fabric()),lc_metadata_allowance_mib(orbiscraft_selected_fabric()),ps4java_shutdown_signal()')
   t=t.replace('orbiscraft_selected_fabric()', '(orbiscraft_selected_fabric()||orbiscraft_selected_forge189())')
  if key=='video_trace':
   t='#include "loading_screen.h"\n'+t
   marker='    ps4java_gpu_trace("window-video-before-open",0,0);';assert t.count(marker)==1
   t=t.replace(marker,'    {int release=orbiscraft_loading_before_game_video();if(release){ps4java_gpu_trace("loading-video-handoff-failed",0,release);return release<0?release:-release;}}\n'+marker)
  if key=='main':
   t='#include "loading_screen.h"\n#include "handoff.h"\n'+t
   t=t.replace('void ps4java_gpu_java_stage(const char* stage){','void ps4java_gpu_java_stage(const char* stage){\n    orbiscraft_loading_stage(stage);')
   marker='    pthread_attr_t attr;code=pthread_attr_init(&attr);';assert t.count(marker)==1
   t=t.replace(marker,'    {int loading=orbiscraft_loading_start(orbiscraft_selected_fabric());ps4java_gpu_trace("startup-display-open",0,loading);orbiscraft_loading_tick();}\n'+marker)
   t=t.replace('uint64_t now=sceKernelGetProcessTime();ps4java_session_telemetry(telemetry,now);','uint64_t now=sceKernelGetProcessTime();orbiscraft_loading_tick();ps4java_session_telemetry(telemetry,now);')
   t=t.replace('if(!exit_code){int c=orbiscraft_return_launcher(exit_code);','{int c=orbiscraft_return_launcher(exit_code);')
   assert 'int main(void){' in t
   t=t.replace('int main(void){','int main(int argc,const char*argv[]){\n    int account_transfer=orbiscraft_handoff_init(argc,argv);')
   t=t.replace('if(!orbiscraft_boot_game()){','if(account_transfer){int visible=orbiscraft_launch_failure_screen(account_transfer);finish(0,visible);}\n    if(!orbiscraft_boot_game()){')
  if key=='main':
   needle='    finish(joined?result.stage:0,code);';assert t.count(needle)==1
   t=t.replace(needle,'    {int wasLoading=orbiscraft_loading_active();int stopped=orbiscraft_loading_end();ps4java_gpu_trace("startup-display-end",0,stopped);if(stopped&&!code)code=stopped;if(joined&&code&&wasLoading){int choice=orbiscraft_launch_failure_screen(code);finish(0,choice);}}\n    if(joined){int returned=orbiscraft_return_launcher(code);orbiscraft_launch_failure_screen(returned?returned:EIO);}'+'\n'+needle)
  if key=='memory_census':t=(HERE/'memory_census.cpp').read_text()
  source.write_text(t);c[c.index('-c')+1]=str(source);dest=out/(key+'.o');c[c.index('-o')+1]=str(dest)
  # Generated headers must precede inherited absolute include directories.
  c[1:1]=['-I',str(ROOT/'native/nio-fs-v1'),'-I',str(out),'-I',str(HERE/'core'),'-I',str(HERE/'auth'),'-I',str(ROOT/'native/dns-policy-v1')]
  run(c,'compile-'+key);sources.append(bind(source));replace[old]=str(dest);objects[key]=bind(dest)
 maincommand=next(x['command']for x in base['commands']if '-c'in x['command']and x['command'][x['command'].index('-o')+1]==base['objects']['main']['path'])
 native=[('io_profile',HERE/'io_profile.c'),('open_recovery',HERE/'core/open_recovery.cpp'),('copy_file',HERE/'core/copy_file.cpp'),('loading_screen',HERE/'core/loading_screen.cpp'),('ui_layout',HERE/'core/ui_layout.cpp'),('directory_policy',HERE/'core/directory_policy.cpp'),('file_budget',HERE/'core/file_budget.cpp'),('store',HERE/'core/store.cpp'),('ui',HERE/'core/ui.cpp'),('platform',HERE/'core/platform.cpp'),('services',HERE/'core/services.cpp'),('catalog_ui',HERE/'core/catalog_ui.cpp'),('account',HERE/'core/account.cpp'),('input_model',HERE/'input/model.cpp'),('orbis_input',HERE/'input/orbis_input.cpp'),('r4_bridge',HERE/'core/r4_bridge.cpp'),('auth_platform_session',HERE/'auth/platform_session.cpp'),('auth_handoff',HERE/'auth/handoff.cpp'),('auth_shared_capability',HERE/'auth/shared_capability.cpp'),('auth_ui',HERE/'auth/native_ui.cpp'),('auth_qr',HERE/'auth/qrcodegen/qrcodegen.c')]
 native.append(('legacy_bridge',ROOT/'native/legacy-runtime-v227/legacy_bridge.cpp'))
 for key,source in native:
  dest=out/(key+'.o');c=list(maincommand);c[0]=str(LLVM/'clang++.exe');c=[x.replace('-std=gnu11','-std=c++17')for x in c];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest)
  while '-include'in c:
   at=c.index('-include');del c[at:at+2]
  if source.suffix=='.c':c=[x.replace('-std=c++17','-std=c11')for x in c];c[1:1]=['-x','c']
  c[1:1]=['-I',str(ROOT/'native/nio-fs-v1'),'-I',str(out),'-I',str(HERE/'core'),'-I',str(HERE/'input'),'-I',str(HERE/'auth'),'-I',str(ROOT/'native/lwjgl/glfw/devices'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include'),'-isystem',str(ROOT/'.deps/openorbis-0.5.4/include/c++/v1')]
  run(c,'compile-launcher-'+key);objects['launcher_'+key]=bind(dest);sources.append(bind(source))
 link=list(next(s['command']for s in base['commands']if '-pie'in s['command']));link.append('--wrap=ps4java_gpu_nio_run_id');link.append('--wrap=sceKernelReserveVirtualRange')
 for old,new in replace.items():assert link.count(old)==1;link[link.index(old)]=new
 link=[x for x in link if x not in [base['objects']['launcher_'+k]['path']for k in ['store','ui','platform']]]
 assert link.count(base['objects']['io_profile']['path'])==1;link.remove(base['objects']['io_profile']['path']);objects['io_profile']=objects['launcher_io_profile']
 pos=next(i for i,x in enumerate(link)if x.endswith('.a'));link[pos:pos]=[objects['launcher_'+k]['path']for k,_ in native]
 assert bind(base['activeJvmArchive']['path'])==base['activeJvmArchive']==modulepath['bootJvmArchive']
 assert link.count(base['activeJvmArchive']['path'])==1
 link[link.index(base['activeJvmArchive']['path'])]=vmPolicy['activeJvmArchive']['path']
 assert link.count(fsPolicy['originalArchive']['path'])==1
 link[link.index(fsPolicy['originalArchive']['path'])]=fsPolicy['archive']['path']
 gpuPolicy=json.loads((ROOT/'artifacts/launcher-gpu-va-2.02-v1.json').read_text());assert bind(gpuPolicy['archive']['path'])==gpuPolicy['archive']
 assert link.count(gpuPolicy['baselineArchive']['path'])==1;link[link.index(gpuPolicy['baselineArchive']['path'])]=gpuPolicy['archive']['path']
 alignmentPolicy=json.loads((ROOT/'artifacts/launcher-vm-align-2.03-v1.json').read_text());assert alignmentPolicy['baselineArchive']==gpuPolicy['archive'] and bind(alignmentPolicy['archive']['path'])==alignmentPolicy['archive'];link[link.index(gpuPolicy['archive']['path'])]=alignmentPolicy['archive']['path']
 placementPath=ROOT/'artifacts/launcher-gpu-placement-2.09-v2.json';placement=json.loads(placementPath.read_text());assert bind(placement['archive']['path'])==placement['archive'];assert link.count(placement['baselineArchive']['path'])==1;link[link.index(placement['baselineArchive']['path'])]=placement['archive']['path']
 demandPath=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';demand=json.loads(demandPath.read_text());assert demand['baselineArchive']==json.loads((ROOT/'artifacts/launcher-gpu-demand-2.13-v1.json').read_text())['archive'] and bind(demand['archive']['path'])==demand['archive'];link[link.index(placement['archive']['path'])]=demand['archive']['path']
 cachePath=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json';cache=json.loads(cachePath.read_text());assert bind(cache['archive']['path'])==cache['archive'];assert link.count(cache['baselineArchive']['path'])==1;link[link.index(cache['baselineArchive']['path'])]=cache['archive']['path']
 link.append('-lSceSaveData')
 legacyPlatform=json.loads((ROOT/'native/legacy-lwjgl2/platform-build.json').read_text());assert link.count(legacyPlatform['baselineArchive']['path'])==1;link[link.index(legacyPlatform['baselineArchive']['path'])]=legacyPlatform['archive']['path']
 elf=out/'orbiscraft-launcher.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-launcher-link')
 payloads=dict(base['minecraftLaunchPayloads']);payloads.update(modulepath['payloads']);payloads['runtime/lib/modules']=imageRow;payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 payloads.update(seed['payloads']);payloads.update(archivePool['payloads']);payloads.update(headless['payloads']);payloads.update(legacy['payloads'])
 for row in seed['files']:payloads[row['packagePath']]={k:row[k]for k in ['path','bytes','sha256']}
 fo=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text())
 for row in fo['files']:payloads[row['packagePath']]={k:row[k]for k in ['path','bytes','sha256']}
 templatePath=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';template=json.loads(templatePath.read_text());assert template['modJarsStillFromOriginalVerifiedSeed']==49 and not template['sourceControllerDataCopied'];assert bind(template['header']['path'])==template['header']
 for row in template['files']:assert bind(row['path'])=={k:row[k]for k in ['path','bytes','sha256']};payloads[row['packagePath']]={k:row[k]for k in ['path','bytes','sha256']}
 trust=json.loads((ROOT/'artifacts/launcher-trust-1.87-v1.json').read_text());payloads['runtime/lib/security/cacerts']=trust['store']
 payloads.pop('runtime/minecraft-libs/authlib-4.0.43.jar',None)
 sources+=[bind(p)for p in (HERE/'core').glob('*.h')]+[bind(p)for p in (HERE/'auth').glob('*.h')]+[bind(__file__)]
 result=dict(base);result.update(legacyPolicy=bind(legacyPath),legacyPlatform=bind(ROOT/'native/legacy-lwjgl2/platform-build.json'),standardTemplatePolicy=bind(templatePath),gpuDemandPolicy=bind(demandPath),gpuPlacementPolicy=bind(placementPath),zinkCachePolicy=bind(cachePath),eglArchiveSetSha256=cache['eglArchiveSetSha256'],vmAlignmentPolicy=bind(ROOT/'artifacts/launcher-vm-align-2.03-v1.json'),pipelineProfilePolicy=bind(ROOT/'artifacts/launcher-pipeline-plan-2.27-v8.json'),gpuVaPolicy=bind(ROOT/'artifacts/launcher-gpu-va-2.02-v1.json'),modCompatibilityPolicy=bind(ROOT/'artifacts/launcher-mod-compat-2.02-v1.json'),activeJvmArchive=vmPolicy['activeJvmArchive'],primitivesSource=vmPolicy['primitivesSource'],vmPolicy=bind(ROOT/'artifacts/launcher-vm-policy-1.97-v1.json'),filesystemPolicy=bind(ROOT/'artifacts/launcher-fs-copy-1.98-v1.json'),archivePool=bind(ROOT/'artifacts/launcher-archive-pool-1.99-v2.json'),externalModules=bind(ROOT/'artifacts/launcher-modulepath-1.95-v1.json'),appVersion='2.27',buildId=identity,status='native_Fabric_input_catalog_install_auth_integration_candidate',baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources,commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,javaSources=[bind(p)for p in js.glob('*.java')],minecraftLaunchPayloads=payloads,consoleTested=False,fabricVerified=False,licensedAuthConfigured=False,publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
