"""AliLauncher by AliHashemYT. Isolated2.36 fix over preserved2.35 providers.

Only transaction validation, its native diagnostics and fresh-frontend return
are changed. The Java25 VM/image/JNI/GPU/audio/input and Java17 bridge stay bound
to the exact existing inputs. This remains a private incremental build.
"""
import json,sys,uuid,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip(),'Commit validated source before final native build'
    out=output('alilauncher-dev236');commands=[];sources=[]
    gamePath=ROOT/'artifacts/minecraft263-game-build-v1.json';frontPath=ROOT/'artifacts/alilauncher-dev235-build-v1.json'
    game=json.loads(gamePath.read_text(encoding='utf8'));front=json.loads(frontPath.read_text(encoding='utf8'))
    for r in [game['executable'],front['executable'],game['image'],front['observerJar'],*game['sources'],*front['sources']]:assert bind(r['path'])==r,'Frozen2.35 input changed: '+r['path']
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gameId='alilauncher-minecraft263-v236-'+uuid.uuid4().hex[:16];frontId='alilauncher-dev236-'+uuid.uuid4().hex[:16]
    gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir()
    oldGameDir=Path(game['outputDirectory']);oldFrontDir=Path(front['outputDirectory'])
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=(oldGameDir/name).read_text(encoding='utf8').replace(game['buildId'],gameId).replace('0.15','0.16');(gd/name).write_text(text,encoding='utf8')
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+frontId+'"\n',encoding='utf8')
    def once(t,a,b):assert t.count(a)==1,a;return t.replace(a,b,1)
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        return r
    def compile_from(receipt,oldObject,source,dest,includes):
        c=list(next(r['command'] for r in receipt['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==oldObject))
        c[1:1]=sum((['-I',str(p)] for p in includes),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest)
        command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    # Preserve and extend the actual kernel capability protocol. Only this game
    # producer adds a public return-intent flag, never account/token arguments.
    handoffSource=ROOT/'native/launcher-v231/auth/handoff.cpp';text=handoffSource.read_text(encoding='utf8')
    text=once(text,'if(envelope.empty())return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);','if(envelope.empty()){const char*args[]={"/app0/eboot.bin","--alilauncher-return-from263=1",nullptr};return sceSystemServiceLoadExec("/app0/eboot.bin",args);}')
    text=once(text,'arguments[]={"/app0/eboot.bin",argument.c_str(),nullptr}','arguments[]={"/app0/eboot.bin","--alilauncher-return-from263=1",argument.c_str(),nullptr}')
    handoff=gd/'handoff.cpp';handoff.write_text(text,encoding='utf8')
    oldMain=next(r for r in game['sources'] if Path(r['path']).name=='game_main.cpp');text=Path(oldMain['path']).read_text(encoding='utf8').replace('0.15','0.16')
    text=once(text,'extern "C" int ali263_finish_transaction(int);','extern "C" int ali263_finish_transaction(int);\nextern "C" unsigned ali263_transaction_phase();\nint lc_atomic(const char*,const char*);')
    text=once(text,'code=ali263_select_transaction();event("experimental-instance-transaction",code);if(code)finish();','code=ali263_select_transaction();event("experimental-instance-validation-phase",int(ali263_transaction_phase()));event("experimental-instance-transaction",code);if(code)finish();')
    text=once(text,'event("actual-process-exit",result);int release=','event("actual-process-exit",result);{char notice[128];snprintf(notice,sizeof(notice),"code=%d\\nphase=%u\\n",result,ali263_transaction_phase());event("startup-failure-notice",lc_atomic("/data/ps4java/port263/last-game-error.ini",notice));}int release=')
    text=once(text,'if(!release){int c=orbiscraft_handoff_exec();event("return-launcher-loadexec-returned",c);}','{int c=orbiscraft_handoff_exec();event("return-launcher-loadexec-returned",c);}')
    mainSource=gd/'game_main.cpp';mainSource.write_text(text,encoding='utf8')
    observerSource=next(r for r in game['sources'] if Path(r['path']).name=='game-graphics.c')
    observer=gd/'game-graphics.c';observer.write_text(Path(observerSource['path']).read_text(encoding='utf8').replace('0.15','0.16'),encoding='utf8')
    replacement={};gameObjects=list(game['objects'])
    for oldName,source in [('game-main.o',mainSource),('transaction.o',HERE/'game236/transaction.cpp'),('handoff.o',handoff)]:
        old=next(r['path'] for r in gameObjects if Path(r['path']).name==oldName);replacement[old]=compile_from(game,old,source,gd/oldName,[gd,ROOT/'native/launcher-v231/core',ROOT/'native/launcher-v231/auth'])
    oldGraphics=str(oldGameDir/'game-graphics.o');replacement[oldGraphics]=compile_from(game,oldGraphics,observer,gd/'game-graphics.o',[gd])
    gameObjects=[bind(replacement.get(r['path'],r['path'])) for r in gameObjects]
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1,old;link[link.index(old)]=new
    command(link,'link-game236-with-unchanged-Java25-runtime')
    newGame=dict(game,buildId=gameId,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=gameObjects,sources=sources[:]+[bind(p) for p in [gd/'java25_identity.h',gd/'sdl_probe_identity.h',gd/'early.h',ROOT/'native/launcher-v231/core/nofollow.h',HERE/'game236/build.py']],commands=commands[:],linkCommand=link,baseline235=bind(gamePath),nativeImageAndPreflightUnchanged=True,transactionRawLstatUsed=False,physicalPs4Tested=False,titleScreenVerified=False)
    report('minecraft263-game-build-v236.json',newGame)
    # The foreground launcher rejects every game ticket when the experimental
    # process explicitly requests UI return. No older world is auto-opened.
    oldHandoff=next(r for r in front['sources'] if Path(r['path']).name=='launcher_auth_handoff.cpp');text=Path(oldHandoff['path']).read_text(encoding='utf8')
    text=once(text,'static std::mutex accountMutex;','static std::mutex accountMutex;\nstatic bool frontendOnly;\nextern "C" int orbiscraft_frontend_only(){return frontendOnly?1:0;}')
    text=once(text,'if(argc<0||argc>64||(argc&&!argv))return EINVAL;','if(argc<0||argc>64||(argc&&!argv))return EINVAL;\n frontendOnly=false;for(int i=0;i<argc;i++)if(argv[i]&&!strcmp(argv[i],"--alilauncher-return-from263=1"))frontendOnly=true;')
    frontHandoff=fd/'launcher_auth_handoff.cpp';frontHandoff.write_text(text,encoding='utf8')
    oldPlatform=next(r for r in front['sources'] if Path(r['path']).name=='launcher_platform.cpp');text=Path(oldPlatform['path']).read_text(encoding='utf8')
    text=once(text,'extern "C" int orbiscraft_boot_game(void){','extern "C" int orbiscraft_frontend_only();\nextern "C" int orbiscraft_boot_game(void){\n if(orbiscraft_frontend_only()){event("experimental263_return_to_frontend_only",0);return 0;}')
    text=once(text,'ui.accountRequired=account!=0;','if(orbiscraft_frontend_only()){FILE*f=fopen("/data/ps4java/port263/last-game-error.ini","rb");if(f){int code=0;unsigned phase=0;if(fscanf(f,"code=%d\\nphase=%u",&code,&phase)==2&&code)ui.message="Minecraft 26.3 stopped (code "+std::to_string(code)+", startup gate "+std::to_string(phase)+"). Native logs retained; existing worlds unchanged.";fclose(f);}}\n ui.accountRequired=account!=0;')
    frontPlatform=fd/'launcher_platform.cpp';frontPlatform.write_text(text,encoding='utf8')
    replacement={};objects=dict(front['objects']);frontSources=[]
    for key,source in [('launcher_auth_handoff',frontHandoff),('launcher_platform',frontPlatform)]:
        old=objects[key]['path'];replacement[old]=compile_from(front,old,source,fd/(key+'.o'),[fd]);objects[key]=bind(replacement[old]);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command']));elf=fd/'alilauncher-dev236.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend236-with-preserved-account-storage-and-game-contract')
    newFront=dict(front,version='2.36',buildId=frontId,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=objects,sources=frontSources+[bind(fd/'identity.h'),bind(HERE/'game236/build.py')],commands=commands,baseline235=bind(frontPath),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v236.json'),preflightInputsUnchanged=True,observerJarUnchanged=True,physicalPs4Tested=False)
    report('alilauncher-dev236-build-v1.json',newFront)
if __name__=='__main__':main()
