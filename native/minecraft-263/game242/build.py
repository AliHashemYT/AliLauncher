"""AliLauncher by AliHashemYT. Actual-client startup observations, not a stall fix.

Keep all renderer/runtime repairs. Add typed native boundary forwarding and a
bounded cooperative JVM observer; no game timer, feature spoof or recovery.
"""
import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from prepare import WRAPS,includes
def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v241.json';fp=ROOT/'artifacts/alilauncher-dev241-build-v1.json';game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'));cp=ROOT/'artifacts/minecraft263-observer-components-v242.json';component=json.loads(cp.read_text(encoding='utf8'))
    for r in [game['executable'],front['executable'],game['image'],front['observerJar'],*game['sources'],*front['sources'],component['jar'],component['source'],component['boundarySource']]:assert bind(r['path'])==r
    target='/app0/game263/boot.jar';oldRow=next(r for r in game['preflight'] if r['target']==target);assert oldRow['file']==component['baselineJar']
    preflight=[dict(r,file=component['jar']) if r['target']==target else r for r in game['preflight']];packaged=[dict(r,file=component['jar']) if r['target']=='game263/boot.jar' else r for r in game['packaged']]
    out=output('alilauncher-dev242');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();gid='alilauncher-minecraft263-v242-'+uuid.uuid4().hex[:16];fid='alilauncher-dev242-'+uuid.uuid4().hex[:16]
    oldLine='{"'+target+'",'+str(oldRow['file']['bytes'])+'ULL,"'+oldRow['file']['sha256']+'"},';newLine='{"'+target+'",'+str(component['jar']['bytes'])+'ULL,"'+component['jar']['sha256']+'"},'
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=(Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid).replace('0.21','0.22')
        if name=='java25_identity.h':assert text.count(oldLine)==1;text=text.replace(oldLine,newLine,1)
        (gd/name).write_text(text,encoding='utf8')
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path']
    def compile_old(build,old,source,dest,paths):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old));c[1:1]=sum((['-I',str(p)] for p in paths),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    mainSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game_main.cpp'));text=mainSource.read_text(encoding='utf8').replace('0.21','0.22')
    text='#include <sys/resource.h>\nextern "C" void ali242_usage_sample();\n'+text
    anchor='jstring directory=env->NewStringUTF(ali263_game_directory());javaInvoked=true;';assert text.count(anchor)==1
    text=text.replace(anchor,'{jclass observer=env->FindClass("org/alilauncher/port263/StartupObserver242");int diagnostic=checkException(env,"startup-observer-class");if(!diagnostic&&!observer)diagnostic=EPROTO;if(!diagnostic){jmethodID start=env->GetStaticMethodID(observer,"start","()V");diagnostic=checkException(env,"startup-observer-start-method");if(!diagnostic&&start){env->CallStaticVoidMethod(observer,start);diagnostic=checkException(env,"startup-observer-start-exception");}}event("startup-observer-start-result",diagnostic);}'+anchor,1)
    anchor='    event("DestroyJavaVM-begin",0);';assert text.count(anchor)==1
    text=text.replace(anchor,'    {jclass observer=env->FindClass("org/alilauncher/port263/StartupObserver242");int diagnostic=checkException(env,"startup-observer-stop-class");if(!diagnostic&&observer){jmethodID stop=env->GetStaticMethodID(observer,"stop","()V");diagnostic=checkException(env,"startup-observer-stop-method");if(!diagnostic&&stop){env->CallStaticVoidMethod(observer,stop);diagnostic=checkException(env,"startup-observer-stop-exception");}}event("startup-observer-stop-result",diagnostic);}\n'+anchor,1)
    assert text.count('ali263_game_telemetry();}}')==1
    text=text.replace('ali263_game_telemetry();}}','ali263_game_telemetry();ali242_usage_sample();}}',1)
    text+='''\nextern "C" void ali242_boundary(int stage,int returning,int value){
 static unsigned calls[10][2]={};
 static const char* names[10][2]={{"invalid","invalid"},{"vma-create-enter","vma-create-return"},{"properties2-enter","properties2-return"},{"memory-properties2-enter","memory-properties2-return"},{"shaderc-init-enter","shaderc-init-return"},{"shaderc-compile-enter","shaderc-compile-return"},{"freetype-init-enter","freetype-init-return"},{"sdl-create-window-enter","sdl-create-window-return"},{"spvc-create-enter","spvc-create-return"},{"spvc-parse-enter","spvc-parse-return"}};
 if(stage<1||stage>9||returning<0||returning>1||__atomic_fetch_add(&calls[stage][returning],1,__ATOMIC_RELAXED)>=8)return;
 const int saved=errno;event(names[stage][returning],value);errno=saved;
}
extern "C" void ali242_usage_sample(){
 const int saved=errno;struct Guarded{uint64_t before;struct rusage value;uint64_t after;} u={};u.before=u.after=UINT64_C(0x82d17fa4a980c623);errno=0;int result=getrusage(RUSAGE_SELF,&u.value);int status=result?(errno?errno:EIO):0;uint64_t user=0,system=0;
 if(u.before!=UINT64_C(0x82d17fa4a980c623)||u.after!=UINT64_C(0x82d17fa4a980c623))status=EFAULT;
 if(!status&&(u.value.ru_utime.tv_sec<0||u.value.ru_stime.tv_sec<0||u.value.ru_utime.tv_usec<0||u.value.ru_utime.tv_usec>=1000000||u.value.ru_stime.tv_usec<0||u.value.ru_stime.tv_usec>=1000000))status=EPROTO;
 if(!status){user=uint64_t(u.value.ru_utime.tv_sec)*1000000+u.value.ru_utime.tv_usec;system=uint64_t(u.value.ru_stime.tv_sec)*1000000+u.value.ru_stime.tv_usec;}
 pthread_mutex_lock(&log_lock);if(trace){fprintf(trace,"{\\"kind\\":\\"startup-process-cpu\\",\\"elapsedUs\\":%llu,\\"status\\":%d,\\"userCpuUs\\":%llu,\\"systemCpuUs\\":%llu}\\n",(unsigned long long)(sceKernelGetProcessTime()-began),status,(unsigned long long)user,(unsigned long long)system);fflush(trace);}pthread_mutex_unlock(&log_lock);errno=saved;
}\n'''
    main=gd/'game_main.cpp';main.write_text(text,encoding='utf8');oldMain=next(r['path'] for r in game['objects'] if Path(r['path']).name=='game-main.o')
    oldGraphics=str(Path(game['outputDirectory'])/'game-graphics.o');graphics=gd/'game-graphics.c';graphics.write_text(Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game-graphics.c')).read_text(encoding='utf8').replace('0.21','0.22'),encoding='utf8')
    replacement={oldMain:compile_old(game,oldMain,main,gd/'game-main.o',[gd]),oldGraphics:compile_old(game,oldGraphics,graphics,gd/'game-graphics.o',[gd])}
    hook=gd/'native-boundaries242.o';compile_old(game,oldGraphics,HERE/'game242/native_boundaries.c',hook,[gd,*includes()])
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    link.insert(link.index(next(s for s in link if Path(s).name=='game-main.o'))+1,str(hook));link[1:1]=['--wrap='+s for s in WRAPS];command(link,'link-real-game242-with-typed-startup-observation')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],component['source'],bind(HERE/'game242/prepare.py'),bind(HERE/'game242/build.py')]
    report('minecraft263-game-build-v242.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,preflight=preflight,packaged=packaged,baseline241=bind(gp),startupObserver=dict(component=bind(cp),jar=component['jar'],baselineJar=component['baselineJar'],hookObject=bind(hook),wrapSymbols=WRAPS,gameDeadlineAdded=False),physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];origin=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp'));source=fd/(key+'.cpp');source.write_bytes(origin.read_bytes());dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,[fd]);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev242.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend242-preserving-launch-and-account-contract')
    report('alilauncher-dev242-build-v1.json',dict(front,version='2.42',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game242/build.py')],commands=commands,baseline241=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v242.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
