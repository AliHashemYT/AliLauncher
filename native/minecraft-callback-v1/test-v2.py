"""Real upstream GLFW callback slot, wrapper, JNI and Java callback handoff."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-callback-reference-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-callback-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};commands=[]
 def bind(p,row=None):
  v=binding(p);assert row is None or v==row;assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);bind(HERE/'window_scope.c');host=read('glfw-java-desktop-reference.json');foundation=read('glfw34-foundation-desktop-reference.json');java=read('glfw-java-port-build.json');provider=read('glfw-provider-build.json');native=read('glfw34-native-build.json');oldout=Path(host['outputDirectory']);source=Path(native['outputDirectory'])/'source'
 for n in ('lwjgl.dll','lwjgl_opengl.dll'):
  bind(oldout/n);shutil.copyfile(oldout/n,out/n);bind(out/n)
 env=dict(os.environ);env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','');env['GALLIUM_DRIVER']='softpipe';env['LIBGL_ALWAYS_SOFTWARE']='true'
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0 and 'WARNING in native method' not in r.stdout+r.stderr,str(log);return r.stdout
 fixture=out/'fixture.c';fixture.write_text(r'''#define GLFW_INCLUDE_NONE
#include <GLFW/glfw3.h>
#include <jni.h>
#include <errno.h>
#include "window.h"
static int mode,errors,checks;
static void error(int code,const char* text){(void)code;(void)text;++errors;}
void ps4java_gpu_trace(const char* n,int s,int c){(void)n;(void)s;if(c)checks=-10000;}
int __real_ps4java_gpu_window_probe(Ps4JavaGpuWindowReport* r){(void)r;glfwSetErrorCallback(error);glfwInitHint(0x6fffffff,0);errno=EACCES;return mode;}
extern int __wrap_ps4java_gpu_window_probe(Ps4JavaGpuWindowReport*);
JNIEXPORT jint JNICALL Java_CallbackReference_exercise(JNIEnv* e,jclass c,jint m){(void)e;(void)c;mode=m;int before=errors;errno=0;int rc=__wrap_ps4java_gpu_window_probe(NULL);if(rc!=m||errno!=EACCES||errors!=before+1)return -1;return ++checks;}
JNIEXPORT jlong JNICALL Java_CallbackReference_leak(JNIEnv* e,jclass c){(void)e;(void)c;glfwSetErrorCallback(error);return (jlong)(uintptr_t)error;}
JNIEXPORT void JNICALL Java_CallbackReference_trigger(JNIEnv* e,jclass c){(void)e;(void)c;glfwInitHint(0x6fffffff,0);}
''');bind(fixture)
 flags=['-std=gnu11','-O2','-I',source/'include','-I',ROOT/'native/gpu/window-v117','-I',JDK/'include','-I',JDK/'include/win32']
 objects=[]
 for i,p in enumerate((HERE/'window_scope.c',fixture)):
  obj=out/(str(i)+'.o');run([LLVM/'clang.exe',*flags,'-c',p,'-o',obj],'compile-'+str(i));objects.append(str(obj));bind(obj)
 link=list(next(r['command'] for r in host['commands'] if '-shared' in r['command']));link=[str(out/'lwjgl_glfw.dll') if p==str(oldout/'lwjgl_glfw.dll') else p for p in link];link[-2:-2]=objects
 for p in link:
  if Path(p).is_file():bind(p)
 run(link,'link-same-glfw-provider-and-wrapper');bind(out/'lwjgl_glfw.dll')
 driver=out/'CallbackReference.java';driver.write_text(r'''import org.lwjgl.glfw.*;
import static org.lwjgl.glfw.GLFW.*;
public class CallbackReference{
 static native int exercise(int mode);static native long leak();static native void trigger();static int checks;
 static void check(boolean v){if(!v)throw new AssertionError("callback "+checks);++checks;}
 public static void main(String[] args)throws Exception{
  System.load(args[0]);check(nglfwSetErrorCallback(0)==0);
  long nativePointer=leak();check(nativePointer!=0);check(nglfwSetErrorCallback(0)==nativePointer);
  int nativeChecks=0;for(int mode:new int[]{0,1,5,22,92,110}){check(exercise(mode)==++nativeChecks);check(nglfwSetErrorCallback(0)==0);}
  int[] a={0},b={0};GLFWErrorCallback first=GLFWErrorCallback.create((c,p)->a[0]++),second=GLFWErrorCallback.create((c,p)->b[0]++);
  try{check(glfwSetErrorCallback(first)==null);trigger();check(a[0]==1);
   for(int mode:new int[]{0,1,5,22,92,110}){check(exercise(mode)==++nativeChecks);check(nglfwSetErrorCallback(first.address())==first.address());trigger();}
   check(a[0]==7);check(glfwSetErrorCallback(second).address()==first.address());trigger();check(b[0]==1);check(glfwSetErrorCallback((GLFWErrorCallbackI)null).address()==second.address());
  }finally{nglfwSetErrorCallback(0);first.free();second.free();}
  check(nglfwSetErrorCallback(0)==0);System.out.println("CALLBACK_HANDOFF_PASS checks="+checks+" nativeCases="+nativeChecks);
 }
}''');bind(driver);cp=os.pathsep.join((java['coreJar']['path'],java['glJar']['path'],java['jar']['path']));run([JDK/'bin/javac.exe','--release','17','-cp',cp,'-d',out/'classes',driver],'compile-java');text=run([JDK/'bin/java.exe','-Xint','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.opengl.explicitInit=true','-Djava.library.path='+str(out),'-cp',str(out/'classes')+os.pathsep+cp,'CallbackReference',out/'lwjgl_glfw.dll'],'execute-real-glfw-and-java-callbacks')
 import re
 m=re.search(r'CALLBACK_HANDOFF_PASS checks=(\d+) nativeCases=(\d+)',text);assert m and int(m[2])==12
 result=dict(schema=1,status='real_glfw_native_probe_and_java_callback_handoff_passed',source=bind(HERE/'window_scope.c'),test=bind(__file__),checks=int(m[1]),nativeCases=12,priorNullAndJavaCallbackRestored=True,returnAndErrnoPreserved=True,foreignNativeCallbackReproduced=True,actualDesktopJniAndLibffiExecuted=True,gpuEndpointsInjected=True,consoleTested=False,nativePlay=False,outputDirectory=str(out),commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
