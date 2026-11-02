from pathlib import Path
from datetime import datetime, timezone
import json, subprocess, os, shutil
from wsi_build import ROOT, HERE, LLVM, bind

def main():
    target=ROOT/'artifacts/display-native-1.76-v3.json'; assert not target.exists()
    base=json.loads((ROOT/'artifacts/gpu-input-reference-1.24.json').read_text())
    out=Path('D:/PS4-Java-Builds/display-native-1.76')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    commands=[]; env=dict(os.environ); env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,label):
        c=list(map(str,c)); p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180,cwd=out)
        log=out/(label+'.log'); log.write_text(p.stdout+p.stderr); commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert not p.returncode,str(log)
        print(label+' passed',flush=True); return p.stdout
    def template(source,host):
        return list(next(c['command'] for c in base['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==str(ROOT/'native/gpu/input-v124'/source) and (('--target=x86_64-pc-freebsd12-elf' in c['command'])!=host)))
    source=HERE/'platform_v4.c'; obj=out/'orbis-17-platform.o'; c=template('platform.c',False)
    c[c.index('-c')+1]=str(source); c[c.index('-o')+1]=str(obj); run(c,'compile-target-platform')
    archive=out/'libglfw_orbis_gpu_input.a'; shutil.copyfile(base['archive']['path'],archive); archive.chmod(0o666)
    # Use the actual old member name so replacement cannot append a second adapter.
    old_object=Path(template('platform.c',False)[template('platform.c',False).index('-o')+1])
    renamed=out/old_object.name; shutil.copyfile(obj,renamed)
    run([LLVM/'llvm-ar.exe','r',archive,renamed],'replace-only-platform-member')
    oldmembers=run([LLVM/'llvm-ar.exe','t',base['archive']['path']],'old-members').splitlines()
    newmembers=run([LLVM/'llvm-ar.exe','t',archive],'new-members').splitlines(); assert oldmembers==newmembers
    hostobj=out/'host-platform.o'; c=template('platform.c',True)
    c[c.index('-c')+1]=str(source); c[c.index('-o')+1]=str(hostobj); c.insert(1,'-DPS4JAVA_DISPLAY_REFERENCE=1'); run(c,'compile-host-platform')
    prior=ROOT/'native/gpu/glfw-v117/reference.c'; text=prior.read_text()
    text=text.replace('/* Genuine GLFW execution;', '/* Altered for Orbis resolution/rollback verification. Genuine GLFW execution;')
    text=text.replace('interval==1','(interval==0||interval==1)').replace('clears==2','clears==4')
    text=text.replace('static EGLContext current;','static int fail_once;\nstatic EGLContext current;')
    text=text.replace('if(fail_surface)return EGL_NO_SURFACE;','if(fail_surface||fail_once){fail_once=0;return EGL_NO_SURFACE;}')
    extra='''
    int modes_count=0;const GLFWvidmode* modes=glfwGetVideoModes(glfwGetPrimaryMonitor(),&modes_count);
    check(modes&&modes_count==3&&modes[0].width==1280&&modes[1].width==1600&&modes[2].width==1920,"three supported native sizes");
    glfwSwapInterval(0);glfwShowWindow(w);glfwFocusWindow(w);glfwSetCursorPos(w,640,360);glfwSetWindowSize(w,1600,900);glfwGetFramebufferSize(w,&width,&height);
    check(width==1600&&height==900&&contexts==1&&surfaces==1&&current==context,"900p EGL resize retains context");
    double mx,my;glfwGetCursorPos(w,&mx,&my);check(mx==800&&my==450,"mouse coordinates scale with framebuffer");
    glfwSetWindowMonitor(w,glfwGetPrimaryMonitor(),0,0,1920,1080,60);glfwGetFramebufferSize(w,&width,&height);
    check(width==1920&&height==1080&&glfwGetWindowMonitor(w),"console fullscreen 1080p");
    glfwSetWindowMonitor(w,NULL,0,0,1280,720,60);glfwGetFramebufferSize(w,&width,&height);
    check(width==1280&&height==720&&!glfwGetWindowMonitor(w),"leave fullscreen restores console geometry");
    glfwSetInputMode(w,GLFW_CURSOR,GLFW_CURSOR_DISABLED);glfwSetCursorPos(w,12345,23456);glfwSetWindowSize(w,1600,900);glfwGetCursorPos(w,&mx,&my);check(mx==12345&&my==23456,"captured relative mouse position is never rescaled");glfwSetWindowSize(w,1280,720);glfwSetInputMode(w,GLFW_CURSOR,GLFW_CURSOR_NORMAL);
    fail_once=1;glfwSetWindowSize(w,1600,900);glfwGetFramebufferSize(w,&width,&height);
    check(width==1280&&height==720&&contexts==1&&surfaces==1&&current==context,"failed surface rolls back without losing GL context");
'''
    anchor='    glfwSetWindowSize(w,640,360);'; assert text.count(anchor)==1; text=text.replace(anchor,extra+anchor)
    text='''#include <stdint.h>
#include "video_trace.h"
static uint64_t test_us=1;
static Ps4JavaGpuVideoStats test_video;
unsigned long long ps4java_mc_now_us(void){return test_us;}
void ps4java_gpu_video_stats(Ps4JavaGpuVideoStats* s){*s=test_video;}
int ps4java_resolution_admit(int w,int h){return w==1280&&h==720||w==1600&&h==900||w==1920&&h==1080?0:12;}
extern void ps4java_display_tick(void);
''' +text
    text=text.replace('    GLFWwindow* w=glfwCreateWindow(1280,720,"GPU foundation",NULL,NULL);', '    check(!_putenv_s("ORBIS_START_MODE","1920x1080"),"direct startup configuration");GLFWwindow* direct=glfwCreateWindow(1280,720,"direct1080",NULL,NULL);check(direct!=NULL,"direct1080 context");int dw,dh;glfwGetFramebufferSize(direct,&dw,&dh);check(dw==1920&&dh==1080,"direct1080 uses configured initial extent");glfwDestroyWindow(direct);direct=glfwCreateWindow(1280,720,"recover1080",NULL,NULL);check(direct!=NULL,"unclean high-mode restart context");glfwGetFramebufferSize(direct,&dw,&dh);check(dw==1280&&dh==720,"pending marker forces next startup720p");glfwDestroyWindow(direct);remove("display.pending");check(!_putenv_s("ORBIS_START_MODE",""),"clear direct startup setting");\n    GLFWwindow* w=glfwCreateWindow(1280,720,"GPU foundation",NULL,NULL);')
    text=text.replace('    int modes_count=0;', '''    glfwSetWindowSize(w,1920,1080);test_video.handle=-1;ps4java_display_tick();test_us+=6000000;ps4java_display_tick();glfwGetFramebufferSize(w,&width,&height);check(width==1280&&height==720,"unacknowledged 1080p automatically recovers 720p");
    glfwSetWindowSize(w,1920,1080);test_video.handle=1;test_video.width=1920;test_video.height=1080;test_video.acknowledged+=3;ps4java_display_tick();test_us+=6000000;ps4java_display_tick();glfwGetFramebufferSize(w,&width,&height);check(width==1920&&height==1080,"acknowledged real extent retains 1080p");glfwSetWindowSize(w,1280,720);
    int modes_count=0;''')
    ref=out/'display_reference.c'; ref.write_text(text); refobj=out/'display_reference.o'
    old_compile=next(x['command'] for x in base['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(prior))
    c=list(old_compile); c[1:1]=['-I',str(ROOT/'native/gpu/window-v117')]; c[c.index('-c')+1]=str(ref); c[c.index('-o')+1]=str(refobj); run(c,'compile-actual-GLFW-resize-fixture')
    link=list(next(c['command'] for c in base['commands'] if Path(c['command'][0]).name=='clang.exe' and '-static' in c['command'] and '-c' not in c['command']))
    old_platform=template('platform.c',True); platform_old=old_platform[old_platform.index('-o')+1]
    old_ref=old_compile[old_compile.index('-o')+1]
    link[link.index(platform_old)]=str(hostobj); link[link.index(old_ref)]=str(refobj)
    exe=out/'display-reference.exe'; link[link.index('-o')+1]=str(exe); run(link,'link-host-actual-GLFW')
    results={}
    for name,args in [('integration',[]),('close-failure',['--close-failure'])]: results[name]=run([exe,*args],'execute-'+name)
    result=dict(schema=1,status='actual_GLFW_resolution_fullscreen_and_rollback_host_passed_target_compiled',outputDirectory=str(out),archive=bind(archive),source=bind(source),retainedArchive=base['archive'],changedArchiveMembers=[old_object.name],results=results,commands=commands,consoleTested=False,physical1080OutputVerified=False)
    target.write_text(json.dumps(result,indent=2)+'\n'); print(str(target))

if __name__=='__main__': main()
