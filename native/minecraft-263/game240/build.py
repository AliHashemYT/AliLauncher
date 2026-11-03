"""AliLauncher by AliHashemYT. Isolated loader dispatch and outcome reporting.

Reuse the exact2.39 Java25 VM/image/JNI, all61 inputs, and Java17 frontend
body. Recompile every changed native component; never edit the old outputs.
"""
import json,shutil,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from loader_patch import prepare

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v239.json';fp=ROOT/'artifacts/alilauncher-dev239-build-v1.json';game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'))
    for r in [game['executable'],front['executable'],game['image'],front['observerJar'],*game['sources'],*front['sources']]:assert bind(r['path'])==r
    out=output('alilauncher-dev240');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();gid='alilauncher-minecraft263-v240-'+uuid.uuid4().hex[:16];fid='alilauncher-dev240-'+uuid.uuid4().hex[:16]
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:(gd/name).write_text((Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid).replace('0.19','0.20'),encoding='utf8')
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path']
    def compile_old(build,old,source,dest,includes):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old))
        c[1:1]=sum((['-I',str(p)] for p in includes),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    def once(text,a,b):assert text.count(a)==1,a;return text.replace(a,b,1)
    loader=prepare(gd);c=list(loader['compileCommand']);c[c.index('-c')+1]=loader['source']['path'];c[c.index('-o')+1]=str(gd/'vkloader240.o');command(c,'compile-actual-Orbis-global-Vulkan-dispatch');loader['object']=bind(gd/'vkloader240.o')
    mainSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game_main.cpp'));text=mainSource.read_text(encoding='utf8').replace('0.19','0.20')
    text='#include "startup_notice.h"\nextern "C" void ali240_presentation_counts(unsigned*,unsigned*);\n'+text
    a='{char notice[128];snprintf(notice,sizeof(notice),"code=%d\\nphase=%u\\n",result,ali263_transaction_phase());event("startup-failure-notice",lc_atomic("/data/ps4java/port263/last-game-error.ini",notice));}'
    b='{Ali240Notice outcome;outcome.code=result;outcome.phase=ali263_transaction_phase();ali240_presentation_counts(&outcome.submitted,&outcome.acknowledged);outcome.presentationEvidence=true;event("presentation-acknowledged-at-exit",int(outcome.acknowledged));char notice[256];ali240_write_notice(notice,sizeof(notice),outcome);event("startup-failure-notice",lc_atomic("/data/ps4java/port263/last-game-error.ini",notice));}'
    text=once(text,a,b)
    text+='\nextern "C" void ali240_vulkan_marker(int stage,int value){static unsigned calls[5]={};if(stage<1||stage>4||__atomic_fetch_add(&calls[stage],1,__ATOMIC_RELAXED)>=32)return;event(stage==1?"vulkan-layer-count-query":stage==2?"vulkan-layer-data-query":stage==3?"vulkan-requested-layer-count":"vulkan-create-instance-result",value);}\n'
    main=gd/'game_main.cpp';main.write_text(text,encoding='utf8');oldMain=next(r['path'] for r in game['objects'] if Path(r['path']).name=='game-main.o')
    oldGraphics=str(Path(game['outputDirectory'])/'game-graphics.o');graphicsSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game-graphics.c'))
    text=graphicsSource.read_text(encoding='utf8').replace('0.19','0.20')+'\nvoid ali240_presentation_counts(unsigned* submitted,unsigned* acknowledged){Ps4JavaGpuVideoStats v;ps4java_gpu_video_stats(&v);*submitted=v.submitted>0?(unsigned)v.submitted:0;*acknowledged=v.acknowledged>0?(unsigned)v.acknowledged:0;}\n'
    graphics=gd/'game-graphics.c';graphics.write_text(text,encoding='utf8')
    replacement={oldMain:compile_old(game,oldMain,main,gd/'game-main.o',[gd,HERE/'game240']),oldGraphics:compile_old(game,oldGraphics,graphics,gd/'game-graphics.o',[gd]),loader['baselineObject']['path']:loader['object']['path']}
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1,old;link[link.index(old)]=new
    command(link,'link-real-game240-with-retained-runtime-and-GPU')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,loader['source'],loader['header'],loader['originalSource'],loader['originalHeader'],*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(HERE/'game240/startup_notice.h'),bind(HERE/'game240/loader_patch.py'),bind(HERE/'game240/build.py')]
    newGame=dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline239=bind(gp),loaderProvider=loader,physicalPs4Tested=False,titleScreenVerified=False)
    report('minecraft263-game-build-v240.json',newGame)
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];origin=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp'));text=origin.read_text(encoding='utf8')
        if key=='launcher_platform':
            a='int code=0;unsigned phase=0;if(fscanf(f,"code=%d\\nphase=%u",&code,&phase)==2&&code)ui.message="Minecraft 26.3 stopped (code "+std::to_string(code)+", startup gate "+std::to_string(phase)+"). Native logs retained; existing worlds unchanged.";'
            b='Ali240Notice outcome;char message[320];if(ali240_read_notice(f,&outcome)&&ali240_notice_text(outcome,message,sizeof(message)))ui.message=message;'
            text='#include "startup_notice.h"\n'+once(text,a,b)
        source=fd/(key+'.cpp');source.write_text(text,encoding='utf8');dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,[fd,HERE/'game240']);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev240.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend240-with-presentation-outcome-notice')
    report('alilauncher-dev240-build-v1.json',dict(front,version='2.40',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game240/startup_notice.h'),bind(HERE/'game240/build.py')],commands=commands,baseline239=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v240.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
