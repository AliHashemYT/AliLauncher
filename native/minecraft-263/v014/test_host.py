"""Execute the real Java Vulkan pipeline with official Windows JNI/SDL.

Only platform identity, native observation and device selection are adapted.
This is a Windows driver integration check, never a physical Orbis pass.
AliLauncher — created and maintained by AliHashemYT.
"""
import sys,pathlib,struct
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import *
out=output('java25-v014-host-reference');commands=[]
def checked(c,label,timeout=60):
    r=run(c,out,label,timeout);commands.append(r)
    assert not r['exitCode'],r['log']['path']
    return Path(r['log']['path']).read_text(encoding='utf8')
def once(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b,1)
target=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'))
assert bind(target['rawMetadata']['path'])==target['rawMetadata']
m=json.loads(Path(target['rawMetadata']['path']).read_text(encoding='utf8'))
natives=[];descriptors=[]
for name in ['org.lwjgl:lwjgl:3.4.3:natives-windows','org.lwjgl:lwjgl-sdl:3.4.3:natives-windows']:
    a=next(x['downloads']['artifact'] for x in m['libraries'] if x['name']==name)
    p=out/(name.split(':')[1]+'-windows-reference-only.jar')
    checked(['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','30','--max-filesize',a['size'],'--output',p,a['url']],'fetch-'+name.split(':')[1],35)
    data=p.read_bytes();assert len(data)==a['size'] and hashlib.sha1(data).hexdigest()==a['sha1']
    natives.append(bind(p));descriptors.append(a)
b=json.loads((ROOT/'artifacts/java25-lwjgl343-build-v014.json').read_text(encoding='utf8'))
for r in b['jars']:assert bind(r['file']['path'])==r['file']
shader=next(x for x in b['sources'] if Path(x['path']).name=='ShaderWords.java');assert bind(shader['path'])==shader
text=(P/'Native25Lwjgl.java').read_text(encoding='utf8')
text=once(text,'private static native void phase(int value);','private static void phase(int value){System.out.println("HOST_PHASE "+value);}')
text=once(text,'private static native void marker(String stage,int value,int code);','private static void marker(String stage,int value,int code){System.out.println("HOST_MARKER "+stage+" "+value+" "+code);}')
text=once(text,'private static native int prepare();','private static int prepare(){return 0;}')
text=once(text,'private static native int waitFrames(int count);','private static int waitFrames(int count){return 0;}')
text=once(text,'private static native int finish(int code,int vendor,int frames,int draws,long elapsedUs,boolean cleanup);','private static int finish(int code,int vendor,int frames,int draws,long elapsedUs,boolean cleanup){if(code!=0||!cleanup||frames<4||frames!=draws||elapsedUs<12000000)throw new AssertionError("HOST_FINISH");return 0;}')
text=once(text,'private static native boolean graphicsCleanupSafe();','private static boolean graphicsCleanupSafe(){return true;}')
text=once(text,'Platform.get().name().equals("ORBIS")','Platform.get().name().equals("WINDOWS")')
text=once(text,'PAGE_SIZE==16384','PAGE_SIZE==4096')
text=once(text,'W,H,SDL_WINDOW_VULKAN','W,H,SDL_WINDOW_VULKAN|SDL_WINDOW_HIDDEN')
text=once(text,'p.vendorID()==0x1002&&p.deviceType()==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU&&p.deviceNameString().contains("LIVERPOOL")','p.deviceType()!=VK_PHYSICAL_DEVICE_TYPE_CPU')
text=once(text,'physical=d;vendor=p.vendorID();break;','physical=d;vendor=p.vendorID();System.out.println("HOST_GPU "+p.deviceNameString());break;')
text=once(text,'require(waitFrames(presented)==0,"real PS4 VideoOut acknowledgement");','check(vkQueueWaitIdle(queue),"host queue/semaphore completion (NO VideoOut)");')
text=once(text,'phase(304);initialize(s,window,w.get(0),h.get(0));','phase(304);if(Boolean.getBoolean("ali.fail.init"))throw new IllegalStateException("INJECT_init");initialize(s,window,w.get(0),h.get(0));')
text=once(text,'check(vkResetCommandBuffer(command,0),','if(Boolean.getBoolean("ali.fail.acquire"))throw new IllegalStateException("INJECT_acquire");check(vkResetCommandBuffer(command,0),')
text=once(text,'check(vkWaitForFences(device,fence,true,2_000_000_000L),','if(Boolean.getBoolean("ali.fail.fence"))throw new IllegalStateException("INJECT_fence");check(vkWaitForFences(device,fence,true,2_000_000_000L),')
text=once(text,'presentPending=false;','if(Boolean.getBoolean("ali.fail.ack"))throw new IllegalStateException("INJECT_ack");presentPending=false;')
text=once(text,'public static long run() throws Exception {','''public static void main(String[] args) throws Exception {
        String expected=System.getProperty("ali.expected");
        if(expected==null)System.out.println("HOST_RESULT "+run());
        else {
            try {run();throw new AssertionError("Injected failure was ignored");}
            catch(IllegalStateException first) {
                require(first.getMessage().equals(expected),"First failure was replaced");
                require(first.getSuppressed().length==1,"Missing secondary completion failure");
                System.out.println("HOST_FIRST_FAILURE_RETAINED "+expected);
            }
        }
    }
    public static long run() throws Exception {''')
p=out/'Native25Lwjgl.java';p.write_text(text,encoding='utf8')
cp=os.pathsep.join([str(out),*[x['file']['path'] for x in b['jars']],*[x['path'] for x in natives]])
checked([JDK/'javac.exe','--release','25','-cp',cp,'-d',out,p,shader['path'],HERE/'lwjgl343/Lwjgl343Reference.java'],'compile-host-Vulkan-pipeline')
javaCommand=[JDK/'java.exe','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','--enable-native-access=ALL-UNNAMED','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe','-cp',cp]
outputText=checked([*javaCommand,'Native25Lwjgl'],'execute-real-host-Vulkan',90)
assert 'ALI25_JAVA_VULKAN_DRAW_OK' in outputText and 'HOST_PHASE 307' in outputText
for failure in ['init','acquire','fence','ack']:
    result=checked([*javaCommand,'-Dali.fail.'+failure+'=true','-Dali.expected=INJECT_'+failure,'Native25Lwjgl'],'injected-'+failure,30)
    assert 'HOST_FIRST_FAILURE_RETAINED INJECT_'+failure in result
    if failure!='init':assert 'ALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED' in result
    assert 'ALI25_JAVA_VULKAN_DRAW_OK' not in result
report('java25-lwjgl343-host-reference-v014.json',dict(schema=1,status='PC_Windows_actual_Java_Vulkan_pipeline_draw_present_and_cleanup_passed',
    source=bind(P/'Native25Lwjgl.java'),hostAdaptation=bind(p),shaderSource=shader,commands=commands,officialPCNatives=natives,officialDescriptors=descriptors,
    injectedFailureCases=['init','acquire','fence','ack'],firstFailurePreserved=True,
    hostObservationReplacesVideoOut=True,physicalPs4Tested=False,orbisNativeExecuted=False,minecraftExecuted=False,pcNativesPackagedForPs4=False))
