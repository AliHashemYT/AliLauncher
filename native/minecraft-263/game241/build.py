"""AliLauncher by AliHashemYT. Bind the corrected VMA JAR into real startup.

Native VMA, the 2.40 loader repair, Java25 VM, Java17 session and account store
stay unchanged. Rebuild the actual hash contract and classpath together.
"""
import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v240.json';fp=ROOT/'artifacts/alilauncher-dev240-build-v1.json';game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'));vpath=ROOT/'artifacts/minecraft263-vma-components-v241.json';vma=json.loads(vpath.read_text(encoding='utf8'))
    for r in [game['executable'],front['executable'],game['image'],front['observerJar'],*game['sources'],*front['sources'],vma['jar'],vma['patchedSource'],vma['originalSource'],vma['nativeHeader'],vma['layoutSource'],vma['layoutObject'],vma['layoutBytes']]:assert bind(r['path'])==r
    oldTarget='/data/ps4java/port263/content/libraries/org/lwjgl/lwjgl-vma/3.4.3/lwjgl-vma-3.4.3.jar';target='/app0/game263/'+Path(vma['jar']['path']).name
    oldRow=next(r for r in game['preflight'] if r['target']==oldTarget);assert oldRow['file']==vma['upstreamJar'] and game['classpath'].count(oldTarget)==1
    preflight=[dict(r,target=target,file=vma['jar']) if r['target']==oldTarget else r for r in game['preflight']];assert len(preflight)==61
    packaged=[*game['packaged'],dict(target=target.removeprefix('/app0/'),file=vma['jar'])];classpath=[target if p==oldTarget else p for p in game['classpath']]
    out=output('alilauncher-dev241');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();gid='alilauncher-minecraft263-v241-'+uuid.uuid4().hex[:16];fid='alilauncher-dev241-'+uuid.uuid4().hex[:16]
    oldLine='{"'+oldTarget+'",'+str(oldRow['file']['bytes'])+'ULL,"'+oldRow['file']['sha256']+'"},';newLine='{"'+target+'",'+str(vma['jar']['bytes'])+'ULL,"'+vma['jar']['sha256']+'"},'
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=(Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid).replace('0.20','0.21')
        if name=='java25_identity.h':assert text.count(oldLine)==1;text=text.replace(oldLine,newLine,1)
        (gd/name).write_text(text,encoding='utf8')
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path']
    def compile_old(build,old,source,dest,includes):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old));c[1:1]=sum((['-I',str(p)] for p in includes),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    mainSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game_main.cpp'));text=mainSource.read_text(encoding='utf8').replace('0.20','0.21');assert text.count(oldTarget)==1;text=text.replace(oldTarget,target,1).replace('Isolated real Java25 JNI/C1 test, no game data.','Actual Minecraft26.3 Java25/C1 process; isolated game data.')
    main=gd/'game_main.cpp';main.write_text(text,encoding='utf8');oldMain=next(r['path'] for r in game['objects'] if Path(r['path']).name=='game-main.o')
    oldGraphics=str(Path(game['outputDirectory'])/'game-graphics.o');graphics=gd/'game-graphics.c';graphics.write_text(Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='game-graphics.c')).read_text(encoding='utf8').replace('0.20','0.21'),encoding='utf8')
    replacement={oldMain:compile_old(game,oldMain,main,gd/'game-main.o',[gd]),oldGraphics:compile_old(game,oldGraphics,graphics,gd/'game-graphics.o',[gd])}
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-real-game241-with-rebuilt-VMA-JAR-contract')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],vma['patchedSource'],vma['originalSource'],vma['nativeHeader'],vma['layoutSource'],bind(HERE/'game241/vma_patch.py'),bind(HERE/'game241/build.py')]
    report('minecraft263-game-build-v241.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,preflight=preflight,packaged=packaged,classpath=classpath,baseline240=bind(gp),vmaProvider=dict(componentReceipt=bind(vpath),jar=vma['jar'],upstreamJar=vma['upstreamJar'],originalTarget=oldTarget,target=target),physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];origin=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp'));source=fd/(key+'.cpp');source.write_bytes(origin.read_bytes());dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,[fd]);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev241.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend241-preserving-input-account-and-notice')
    report('alilauncher-dev241-build-v1.json',dict(front,version='2.41',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game241/build.py')],commands=commands,baseline240=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v241.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
