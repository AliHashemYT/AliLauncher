"""AliLauncher — created and maintained by AliHashemYT.

Isolated startup cwd/log repair and exact bounded Java-failure capture. Preserve
the physical 2.46 registry pass and all Java25 networking/graphics providers.
"""
import json,re,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from contract import unified_header,verify,advance_markers
def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v246.json';fp=ROOT/'artifacts/alilauncher-dev246-build-v1.json'
    game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'))
    for row in [game['executable'],front['executable'],*game['sources'],*front['sources']]:assert bind(row['path'])==row
    cp=ROOT/'artifacts/minecraft263-observer-components-v247.json';component=json.loads(cp.read_text(encoding='utf8'))
    assert component['baselineJar']==game['startupObserver']['jar']
    preflight=[dict(r,file=component['jar']) if r['target']=='/app0/game263/boot.jar' else r for r in game['preflight']]
    packaged=[dict(r,file=component['jar']) if r['target']=='game263/boot.jar' else r for r in game['packaged']]
    out=output('alilauncher-dev247');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gid='alilauncher-minecraft263-v247-'+uuid.uuid4().hex[:16];fid='alilauncher-dev247-'+uuid.uuid4().hex[:16]
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=advance_markers((Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid))
        if name=='java25_identity.h':text=unified_header(text,preflight)
        (gd/name).write_text(text,encoding='utf8')
    contract=verify(gd/'java25_identity.h',dict(game,preflight=preflight))
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path']
    def compile_old(build,old,source,dest,include):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old))
        c[1:1]=['-I',str(include),'-I',str(HERE/'game247'),'-I',str(ROOT/'native/launcher-v231/core')]
        c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    def once(t,a,b):assert t.count(a)==1,a;return t.replace(a,b,1)
    replacement={}
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        source=gd/name;origin=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name));text=advance_markers(origin.read_text(encoding='utf8'))
        if name=='game_main.cpp':
            assert re.search(r'"-Djava.class.path=([^"\n]+)"',text)[1].split(':')==game['classpath']
            text='#include "startup_paths.hpp"\n'+text
            text=once(text,'int checkException(JNIEnv* env,const char* label){if(!env->ExceptionCheck())return 0;env->ExceptionClear();event(label,EPROTO);return EPROTO;}',
                'static void ali247_exception_event(const char*label,int value){event(label,value);}\n#include "exception_boundary.hpp"\nint checkException(JNIEnv*env,const char*label){return ali247_check_exception(env,label);}')
            anchor='    code=ps4java_net_acquire(ali245_network,ali245_network_stage);'
            text=once(text,anchor,'    code=ali247_startup_paths(ali263_game_directory());event("startup-working-directory-and-logs",code);if(code)goto done;\n'+anchor)
            text=once(text,'    code=orbiscraft_handoff_register(env);event("register-existing-account-handoff",code);',
                '    code=ali247_failure_prepare(env);event("startup-failure-reporter-prepare",code);\n    if(!code){code=orbiscraft_handoff_register(env);event("register-existing-account-handoff",code);}')
            text=once(text,'org/alilauncher/port263/NetworkStartup245','org/alilauncher/port263/NetworkStartup247')
            text=once(text,'    event("DestroyJavaVM-begin",0);','    ali247_failure_release(env);\n    event("DestroyJavaVM-begin",0);')
        source.write_text(text,encoding='utf8');old=str(Path(game['outputDirectory'])/obj);replacement[old]=compile_old(game,old,source,gd/obj,gd)
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-real-game247-working-directory-and-exception-boundary')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],*[bind(HERE/'game247'/n) for n in ['build.py','contract.py','prepare.py','startup_paths.hpp','exception_boundary.hpp','StartupFailure247.java','NetworkStartup247.java']]]
    report('minecraft263-game-build-v247.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline246=bind(gp),preflight=preflight,packaged=packaged,startupObserver=dict(game['startupObserver'],component=bind(cp),jar=component['jar'],baselineJar=component['baselineJar'],failureReporter=component['failureReporterSource']),earlyPreflightContract=contract,startupPathsAndFailureCaptureHost=bind(ROOT/'artifacts/minecraft263-host-checks-v247.json'),physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];source=fd/(key+'.cpp');source.write_bytes(Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp')).read_bytes())
        dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,fd);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev247.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend247-preserve-runtime-and-account-contract')
    report('alilauncher-dev247-build-v1.json',dict(front,version='2.47',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game247/build.py')],commands=commands,baseline246=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v247.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
