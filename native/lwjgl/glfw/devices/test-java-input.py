"""Actual Java/libffi HID callbacks, failure cleanup and Orbis compilation."""
from datetime import datetime,timezone
import importlib.util,json,os,re,subprocess,zipfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
FIXTURE='''import org.lwjgl.glfw.*;
import static org.lwjgl.glfw.GLFW.*;
public final class PhysicalInputReference {
 static native int prepare(int mode);static int checks;
 static void check(boolean ok,String why){checks++;if(!ok)throw new AssertionError(why);}
 public static void main(String[] args)throws Exception{
  System.loadLibrary("lwjgl_glfw");check(Ps4JavaPhysicalInput.installHooks()!=0,"unconfigured source");
  for(int repeat=0;repeat<2;repeat++){
   check(prepare(0)==0,"reference source");check(Ps4JavaPhysicalInputSession.run(args[0])==255,"all actual Java callbacks");
   check(Ps4JavaPhysicalInput.metric(0)==0,"supplied source is never hardware proof");
   check(Ps4JavaPhysicalInput.metric(4)==15 && Ps4JavaPhysicalInput.metric(5)==3,"WASD and buttons");
   check(Ps4JavaPhysicalInput.metric(6)>=4 && Ps4JavaPhysicalInput.metric(7)==4,"native/Java text callbacks");
   check(Ps4JavaPhysicalInput.metric(9)>0 && Ps4JavaPhysicalInput.metric(10)==0 && Ps4JavaPhysicalInput.metric(11)==0,"scroll and clean source");
   check(Ps4JavaPhysicalInput.metric(100)==1 && Ps4JavaPhysicalInput.metric(101)==1,"open/close exactly once");
   check(Ps4JavaPhysicalInput.closeDevices()==0 && Ps4JavaPhysicalInput.metric(101)==1,"close idempotent");
  }
  check(prepare(1)==0,"no events source");check(Ps4JavaPhysicalInputSession.run(args[0])==193,"timeout stays partial and cleans up");
  check(Ps4JavaPhysicalInput.metric(6)==0 && Ps4JavaPhysicalInput.metric(7)==0,"no fabricated keyboard");
  check(prepare(3)==0,"error source");check(Ps4JavaPhysicalInputSession.run(args[0])==193,"read errors do not pass input");
  check(Ps4JavaPhysicalInput.metric(10)>0 && Ps4JavaPhysicalInput.metric(11)>0,"read failures recorded");
  check(prepare(2)==0,"failed open source");boolean failed=false;
  try{Ps4JavaPhysicalInputSession.run(args[0]);}catch(AssertionError expected){failed=true;}
  check(failed && Ps4JavaPhysicalInput.metric(101)==1,"open failure cleanup through Java exception");
  check(prepare(0)==0,"lifetime source");glfwInitHint(GLFW_PLATFORM,GLFW_PLATFORM_NULL);check(glfwInit(),"lifetime init");
  check(Ps4JavaPhysicalInput.installHooks()==0,"lifetime install");check(Ps4JavaPhysicalInput.installHooks()!=0,"duplicate install rejected");
  check(prepare(0)!=0,"live configuration cannot be replaced");check(Ps4JavaPhysicalInput.closeDevices()!=0,"live callbacks cannot lose handles");
  glfwTerminate();check(Ps4JavaPhysicalInput.closeDevices()==0,"termination precedes source close");
  check(Ps4JavaPhysicalInput.metric(-1)<0 && Ps4JavaPhysicalInput.metric(111)<0,"unknown metrics rejected");
  System.out.println("JAVA_PHYSICAL_INPUT_REFERENCE_PASS checks="+checks+" result=255 hardware=0");
 }
}'''

def main():
    out=Path('D:/PS4-Java-Builds/java-physical-input')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting input hash '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('Java input check failed '+str(log))
        return p.stdout
    bind(__file__);here=Path(__file__).parent
    native=read(ROOT/'artifacts/glfw34-native-build.json');host=read(ROOT/'artifacts/glfw34-foundation-desktop-reference.json')
    prior=read(ROOT/'artifacts/glfw-java-desktop-reference.json');provider=read(ROOT/'artifacts/glfw-provider-build.json')
    hid=read(ROOT/'artifacts/glfw-hid-reference.json');devices=read(ROOT/'artifacts/glfw-device-hooks-reference.json')
    base=read(ROOT/'artifacts/openjdk-runtime-image.json');unsupported=read(ROOT/'artifacts/openjdk-unsupported-image.json')
    java=read(ROOT/'artifacts/glfw-java-port-build.json');runner=read(ROOT/'artifacts/glfw-java-runner-build.json')
    for report in (native,host,prior,provider,hid,devices):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    private=Path(native['outputDirectory'])/'source'
    includes=['-I',private/'src','-I',private/'include','-I',here,'-I',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    target_objects=[]
    for name in ('java_input_session.c','orbis_java_input.c'):
        src=here/name;bind(src);obj=out/(src.stem+'-orbis.o');dep=out/(src.stem+'-orbis.d')
        run([b.LLVM/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-D__ORBIS__=1',
             '-isysroot',b.SDK,'-isystem',b.SDK/'include',*includes,'-I',ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include',
             '-I',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include','-MD','-MF',dep,'-c',src,'-o',obj],'compile-'+src.stem)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            path=Path(token.replace('\\ ',' '))
            if path.is_file():bind(path)
        target_objects.append(bind(obj))
    link=list(next(row['command'] for row in hid['commands'] if row['log'].endswith('strict-orbis-hid-link.log')))
    elf=out/'java-input-full-layout-link.elf';link[link.index('-o')+1]=str(elf);link[1:1]=[row['path'] for row in target_objects]
    for value in link:
        if Path(value).is_file():bind(value)
    run(link,'strict-orbis-java-input-link');bind(elf)
    sources=[here/'java_input_session.c',here/'java_input_reference.c',here/'hid_hooks.c',here/'device_hooks.c',Path(provider['source']['path']),Path(provider['inputSource']['path'])]
    host_objects=[]
    for src in sources:
        bind(src);obj=out/(src.stem+'-host.o')
        run([b.LLVM/'clang.exe','-std=gnu11','-O2',*includes,'-I',b.JDK/'include','-I',b.JDK/'include/win32','-c',src,'-o',obj],'compile-host-'+src.stem)
        host_objects.append(str(obj));bind(obj)
    glfw_objects=[row['command'][row['command'].index('-o')+1] for row in host['commands'] if row['command'][0].endswith('clang.exe') and '-c' in row['command']]
    imports=next(row['command'][row['command'].index('-l')+1] for row in host['commands'] if row['command'][0].endswith('llvm-dlltool.exe'))
    for file in (*glfw_objects,imports):bind(file)
    dll=out/'lwjgl_glfw.dll';run([b.LLVM/'clang.exe','-shared','-static',*host_objects,*glfw_objects,imports,'-o',dll],'link-real-glfw-jni');bind(dll)
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):
        original=Path(prior['outputDirectory'])/name;bind(original);shutil.copyfile(original,out/name);bind(out/name)
    session=ROOT/'native/lwjgl/glfw/java/org/lwjgl/glfw/Ps4JavaPhysicalInputSession.java'
    api=session.with_name('Ps4JavaPhysicalInput.java');bind(session);bind(api);classes=out/'classes';classes.mkdir()
    run([b.JDK/'bin/javac.exe','--system','none','--module-path',os.pathsep.join((str(Path(base['directory'])/'classes'),unsupported['sourceClassDirectory'])),
        '--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],runner['fixtureJar']['path'])),'-d',classes,api,session],'compile-actual-java-input')
    jar=out/'ps4-java-input-probe.jar'
    with zipfile.ZipFile(jar,'w') as target:
        for path in sorted(classes.rglob('*.class')):
            bind(path);info=zipfile.ZipInfo(path.relative_to(classes).as_posix(),(2026,7,21,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;target.writestr(info,path.read_bytes())
    jar_row={**bind(jar),'bytes':jar.stat().st_size}
    fixture=out/'PhysicalInputReference.java';fixture.write_text(FIXTURE);bind(fixture);ref_classes=out/'reference-classes';ref_classes.mkdir()
    cp=os.pathsep.join((str(jar),java['coreJar']['path'],java['glJar']['path'],runner['fixtureJar']['path']))
    run([b.JDK/'bin/javac.exe','--release','17','-cp',cp,'-d',ref_classes,fixture],'compile-java-reference')
    output=run([b.JDK/'bin/java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system',
        '-Dorg.lwjgl.opengl.explicitInit=true','-Dps4java.inputProbeMillis=200','-Djava.library.path='+str(out),'-cp',str(ref_classes)+os.pathsep+cp,
        'PhysicalInputReference',jar.as_posix()],'execute-real-java-callbacks')
    match=re.search(r'JAVA_PHYSICAL_INPUT_REFERENCE_PASS checks=(\d+) result=255 hardware=0',output)
    if not match:raise ValueError('Actual Java input callback result absent')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_java_input_and_strict_linked_orbis','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'checks':int(match[1]),'actualResult':255,'fixtureJar':jar_row,'objects':target_objects,'strictLink':b.binding(elf),
        'actualJavaCallbacksExecuted':True,'officialDesktopCoreJniUsed':True,'suppliedInputSource':True,'consoleTested':False,
        'physicalJavaInputVerified':False,'nativePlay':False,'newBindings':['Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_installHooks','Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_closeDevices','Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_metric'],
        'scope':'Actual LWJGL Java/libffi key, character, cursor, button, scroll and mapped-gamepad APIs with supplied samples; repeated lifecycle, partial timeout, read/open failures and cleanup. Actual Orbis source compiles and strict-links. No console or gameplay input claim.'}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-input-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))
if __name__=='__main__':main()
