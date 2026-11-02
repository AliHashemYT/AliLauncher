"""Automatic Java/Mesa frames through production VideoOut copy and drain.

The PC source explicitly supplies kernel calls with hardware=0. Native Orbis
sources also compile and strict-link; this does not establish console frames.
"""
from datetime import datetime,timezone
import importlib.util,json,os,re,subprocess,zipfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE='''import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import org.lwjgl.system.ThreadLocalUtil;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.opengl.GL32C.*;
public final class JavaFrameSessionReference {
 static native int prepare(int mode);static native long metric(int item);static native void mode(int mode);static native int validate();
 static int checks;
 static void check(boolean ok,String why){checks++;if(!ok)throw new AssertionError(why);}
 static long bgra(int c){return (Integer.toUnsignedLong(c)&0xff00ff00L)|((c&255L)<<16)|((c>>>16)&255L);}
 static void corners(){int[] colors={0xff0000ff,0xff00ff00,0xffff0000,0xff00ffff};int[] order={2,3,0,1};
  for(int frame=0;frame<4;frame++)for(int corner=0;corner<4;corner++)
   check(metric(10+frame*4+corner)==bgra(colors[(order[corner]+frame)%4]),"actual scaled corner/frame orientation");
 }
 public static void main(String[] args)throws Exception{
  System.loadLibrary("lwjgl_glfw");check(Ps4JavaFrame.installHooks()!=0,"unconfigured install");
  check(Ps4JavaFrame.closeDevices()!=0 && Ps4JavaFrame.metric(0)<0,"unconfigured close/metric");
  for(int repeat=0;repeat<2;repeat++){
   check(prepare(0)==0,"reference configure");check(Ps4JavaFrameSession.run(args[0])==31,"actual automatic four-frame session");
   check(Ps4JavaFrame.metric(0)==0,"supplied source never hardware proof");
   check(Ps4JavaFrame.metric(4)==4 && Ps4JavaFrame.metric(5)==0 && Ps4JavaFrame.metric(6)==0,"four real Java swaps");
   check(Ps4JavaFrame.metric(100)==4 && Ps4JavaFrame.metric(101)==0 && Ps4JavaFrame.metric(102)==5 && Ps4JavaFrame.metric(103)==0,"four acknowledged flips and buffer handoff");
   check(Ps4JavaFrame.metric(104)==1280 && Ps4JavaFrame.metric(105)==720 && Ps4JavaFrame.metric(106)==1288 && Ps4JavaFrame.metric(107)>0,"dimensions pitch supplied time");
   check(Ps4JavaFrame.metric(7)==0 && Ps4JavaFrame.metric(8)==0,"no fabricated controller input");
   check(metric(0)==1 && metric(1)==1 && metric(2)==1 && metric(3)==0 && metric(4)==4,"source lifecycle/pixel canaries");corners();
  }
  check(prepare(1)==0,"timeout configure");check(Ps4JavaFrameSession.run(args[0])==19,"timeout stays partial, acknowledged on close");
  check(Ps4JavaFrame.metric(4)==0 && Ps4JavaFrame.metric(5)==1 && Ps4JavaFrame.metric(100)==1 && Ps4JavaFrame.metric(101)==0,"timeout accounting and production drain");
  check(metric(2)==1 && metric(3)==0 && metric(4)==1,"pending buffer untouched");
  check(prepare(2)==0,"submit failure configure");check(Ps4JavaFrameSession.run(args[0])==19,"submit failure partial cleanup");
  check(Ps4JavaFrame.metric(5)==1 && Ps4JavaFrame.metric(100)==0 && Ps4JavaFrame.metric(101)==0 && Ps4JavaFrame.metric(102)==2,"submit failure never claims completion");
  check(prepare(3)==0,"open failure configure");boolean failed=false;
  try{Ps4JavaFrameSession.run(args[0]);}catch(AssertionError expected){failed=true;}
  check(failed && metric(0)==1 && metric(1)==1 && metric(2)==1,"exception cleanup after source open failure");
  check(prepare(0)==0,"origin configure");failed=false;
  try{Ps4JavaFrameSession.run(args[0]+".wrong");}catch(AssertionError expected){failed=true;}
  check(failed && metric(0)==0 && metric(1)==0,"wrong origin rejected before native lifecycle");
  check(prepare(0)==0,"lifetime configure");glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);check(glfwInit(),"lifetime GLFW init");
  check(Ps4JavaFrame.installHooks()==0,"lifetime install");check(Ps4JavaFrame.installHooks()!=0,"duplicate install refused");
  check(prepare(0)!=0,"live configure refused");check(Ps4JavaFrame.closeDevices()!=0,"callbacks must end before handoff");
  glfwTerminate();int[] other={0};Thread t=new Thread(()->other[0]=Ps4JavaFrame.closeDevices());t.start();t.join();
  check(other[0]!=0,"wrong thread cannot take borrowed consumer");
  check(Ps4JavaFrame.closeDevices()==0 && Ps4JavaFrame.closeDevices()==0 && metric(1)==1,"same owner closes exactly once");
  check(Ps4JavaFrame.metric(-1)<0 && Ps4JavaFrame.metric(9)<0 && Ps4JavaFrame.metric(108)<0,"unknown metrics rejected");
  check(validate()==10,"malformed native consumer layouts rejected");
  check(prepare(4)==0,"persistent pending source");glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);check(glfwInit(),"pending GLFW init");
  check(Ps4JavaFrame.installHooks()==0,"pending install");
  glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
  glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);glfwWindowHint(GLFW_CONTEXT_CREATION_API,GLFW_OSMESA_CONTEXT_API);
  long window=glfwCreateWindow(640,360,"pending ownership",0,0);check(window!=0,"pending real context");
  glfwMakeContextCurrent(window);GL.create(GLFW::glfwGetProcAddress);check(GL.createCapabilities().OpenGL32,"pending GL32");
  glClearColor(0,1,1,1);glClear(GL_COLOR_BUFFER_BIT);glfwSwapBuffers(window);
  GL.setCapabilities(null);GL.destroy();ThreadLocalUtil.setCapabilities(0);glfwMakeContextCurrent(0);glfwDestroyWindow(window);glfwTerminate();
  check(Ps4JavaFrame.closeDevices()!=0 && Ps4JavaFrame.metric(101)>0,"unacknowledged close fails closed");
  check(prepare(0)!=0 && metric(2)==1 && metric(3)==0,"pending owner cannot be replaced or overwritten");
  mode(0);check(Ps4JavaFrame.closeDevices()==0 && Ps4JavaFrame.metric(101)==0,"explicit supplied acknowledgment permits handoff");
  check(prepare(0)==0,"configuration after acknowledged handoff");check(validate()==10,"canary/layout rejection after recovery");
  System.out.println("JAVA_FRAME_SESSION_REFERENCE_PASS checks="+checks+" result=31 hardware=0");
 }
}'''

def main():
    out=Path('D:/PS4-Java-Builds/java-frame-session')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting frame binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Java frame session check failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    native=read(ROOT/'artifacts/glfw34-native-build.json');host=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json')
    provider=read(ROOT/'artifacts/glfw-provider-build.json');frame=read(ROOT/'artifacts/glfw-java-frame-reference.json')
    previous=read(ROOT/'artifacts/glfw-java-input-reference.json');java=read(ROOT/'artifacts/glfw-java-port-build.json')
    runner=read(ROOT/'artifacts/glfw-java-runner-build.json');base=read(ROOT/'artifacts/openjdk-runtime-image.json')
    unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    for report in (native,host,provider,frame):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source'
    includes=['-I',private/'src','-I',private/'include','-I',here,'-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    targets=[]
    for name in ('java_frame_session.c','orbis_java_frame.c'):
        src=here/name;bind(src);obj=out/(src.stem+'-orbis.o');dep=out/(src.stem+'-orbis.d')
        run([b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1',
            '-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-I',ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include',
            '-I',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include','-MD','-MF',dep,'-c',src,'-o',obj],'compile-orbis-'+src.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        targets.append(bind(obj))
    link=list(next(row['command'] for row in frame['commands'] if row['log'].endswith('strict-orbis-frame-consumer-link.log')))
    elf=out/'java-frame-session-full-layout-link.elf';link[link.index('-o')+1]=str(elf)
    symbols=['Java_org_lwjgl_glfw_Ps4JavaFrame_installHooks','Java_org_lwjgl_glfw_Ps4JavaFrame_closeDevices','Java_org_lwjgl_glfw_Ps4JavaFrame_metric']
    link[1:1]=[row['path'] for row in targets]+['--undefined='+symbol for symbol in symbols]+['--undefined=ps4java_java_frame_configure_orbis']
    for arg in link:
        if Path(arg).is_file():bind(arg)
    run(link,'strict-orbis-java-frame-session-link');bind(elf)
    clock=Path(read(ROOT/'artifacts/glfw-device-hooks-reference.json')['outputDirectory'])/'clock_reference_api.h';bind(clock)
    sources=[here/'java_frame_session.c',here/'orbis_java_frame.c',here/'java_frame_session_reference.c',here/'device_hooks.c',here/'frame_copy.c',here/'orbis_video_consumer.c',Path(provider['source']['path']),Path(provider['inputSource']['path'])]
    objects=[]
    for src in sources:
        bind(src);obj=out/(src.stem+'-host.o')
        run([b.LLVM/'clang.exe','-std=gnu11','-O2','-DPS4JAVA_GLFW_PLATFORM_REFERENCE=1','-I',clock.parent,'-idirafter',b.SDK/'include',
            *includes,'-I',b.JDK/'include','-I',b.JDK/'include/win32','-c',src,'-o',obj],'compile-host-'+src.stem)
        objects.append(str(obj));bind(obj)
    glfw_objects=[row['command'][row['command'].index('-o')+1] for row in host['commands'] if row['command'][0].endswith('clang.exe') and '-c' in row['command']]
    imports=next(row['command'][row['command'].index('-l')+1] for row in host['commands'] if row['command'][0].endswith('llvm-dlltool.exe'))
    for path in (*glfw_objects,imports):bind(path)
    dll=out/'lwjgl_glfw.dll';run([b.LLVM/'clang.exe','-shared','-static',*objects,*glfw_objects,imports,'-o',dll],'link-real-java-frame-jni');bind(dll)
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):
        original=Path(previous['outputDirectory'])/name;bind(original);shutil.copyfile(original,out/name);bind(out/name)
    api=ROOT/'native/lwjgl/glfw/java/org/lwjgl/glfw/Ps4JavaFrame.java';session=api.with_name('Ps4JavaFrameSession.java');bind(api);bind(session)
    classes=out/'classes';classes.mkdir();cp=os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],runner['fixtureJar']['path']))
    for path in cp.split(os.pathsep):bind(path)
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(base['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',cp,'-d',classes,api,session],'compile-actual-java-frame-session')
    jar=out/'ps4-java-frame-probe.jar'
    with zipfile.ZipFile(jar,'w') as target:
        for path in sorted(classes.rglob('*.class')):
            bind(path);info=zipfile.ZipInfo(path.relative_to(classes).as_posix(),(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,path.read_bytes())
    jar_row={**bind(jar),'bytes':jar.stat().st_size}
    fixture=out/'JavaFrameSessionReference.java';fixture.write_text(FIXTURE);bind(fixture);refclasses=out/'reference-classes';refclasses.mkdir()
    run([b.JDK/'bin/javac.exe','--release','17','-cp',str(jar)+os.pathsep+cp,'-d',refclasses,fixture],'compile-java-frame-reference')
    output=run([b.JDK/'bin/java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system',
        '-Dorg.lwjgl.opengl.explicitInit=true','-Dps4java.frameHoldMillis=0','-Djava.library.path='+str(out),'-cp',str(refclasses)+os.pathsep+str(jar)+os.pathsep+cp,
        'JavaFrameSessionReference',jar.as_posix()],'execute-real-java-frame-session')
    match=re.search(r'JAVA_FRAME_SESSION_REFERENCE_PASS checks=(\d+) result=31 hardware=0',output)
    if not match:raise ValueError('Actual Java frame session result absent')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_java_frame_session_and_strict_linked_orbis','outputDirectory':str(out),
        'inputs':list(inputs.values()),'commands':commands,'checks':int(match[1]),'actualResult':31,'fixtureJar':jar_row,
        'objects':targets,'strictLink':b.binding(elf),'newBindings':symbols,'actualJavaGlfwSwapExecuted':True,
        'actualOpenGLTextureDrawExecuted':True,'actualJavaFrameSessionExecuted':True,'productionVideoConsumerExecuted':True,
        'productionPendingFlipDrainExecuted':True,'sourceResolution':[640,360],'destinationResolution':[1280,720],
        'suppliedKernelDriver':True,'sourceHardwareFlag':0,'consoleTested':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Actual joined Java worker, OpenGL3.2/Mesa texture/FBO/default-frame readback, four rotating quadrant frames and GLFW swaps into production copier/VideoOut consumer/drain. PC supplies kernel responses; repeated lifecycle, wrong origin, timeout handoff, submit/open failure, thread ownership, canaries and malformed layouts pass. Production Orbis sources compile and strict-link; no hardware frame/gameplay claim.'}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-frame-session-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))
if __name__=='__main__':main()
