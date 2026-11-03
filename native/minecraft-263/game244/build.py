"""AliLauncher — created and maintained by AliHashemYT.

Keep the confirmed boot-contract repair; capture hidden game-thread stacks.
Derive early image/JAR pins from the same 61-row contract used by full preflight.
"""
import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from contract import unified_header,verify,advance_markers
from prepare import WRAPS,includes

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v243.json';fp=ROOT/'artifacts/alilauncher-dev243-build-v1.json'
    game=json.loads(gp.read_text());front=json.loads(fp.read_text())
    for row in [game['executable'],front['executable'],*game['sources'],*front['sources']]:assert bind(row['path'])==row
    cp=ROOT/'artifacts/minecraft263-observer-components-v244.json';component=json.loads(cp.read_text());assert bind(component['jar']['path'])==component['jar']
    target='/app0/game263/boot.jar';assert next(r['file'] for r in game['preflight'] if r['target']==target)==component['baselineJar']
    preflight=[dict(r,file=component['jar']) if r['target']==target else r for r in game['preflight']]
    packaged=[dict(r,file=component['jar']) if r['target']=='game263/boot.jar' else r for r in game['packaged']]
    out=output('alilauncher-dev244');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gid='alilauncher-minecraft263-v244-'+uuid.uuid4().hex[:16];fid='alilauncher-dev244-'+uuid.uuid4().hex[:16]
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
        c[1:1]=sum((['-I',str(p)] for p in ([include,*includes()] if source.name=='native_boundaries.c' else [include])),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    replacement={}
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        source=gd/name;origin=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name))
        text=advance_markers(origin.read_text(encoding='utf8')).replace('hash-major69-probe','hash-game-boot-jar')
        if name=='game_main.cpp':
            import re
            text,count=re.subn(r'"-Djava.class.path=[^"\n]+"',lambda _:'"-Djava.class.path='+':'.join(game['classpath'])+'"',text);assert count==1
            assert 'datafixerupper/10.0.21/datafixerupper-10.0.21.jar' in text and 'datafixerupper/10.0.22/' not in text
        if name=='game_main.cpp':
            assert text.count('StartupObserver242')==2
            text=text.replace('StartupObserver242','StartupObserver244')
            text=text.replace('calls[10][2]','calls[24][2]').replace('names[10][2]','names[24][2]').replace('stage>9','stage>23')
            old='{"spvc-parse-enter","spvc-parse-return"}};'
            labels=['sdl-minimum-size','sdl-current-driver','sdl-window-position','sdl-pixel-size','sdl-vulkan-surface','sdl-sync-window','sdl-show-window','sdl-set-position','wsi-surface-support','wsi-surface-capabilities','wsi-surface-formats','wsi-present-modes','wsi-surface-capabilities2','wsi-create-swapchain']
            assert text.count(old)==1
            text=text.replace(old,'{"spvc-parse-enter","spvc-parse-return"},'+','.join('{"'+n+'-enter","'+n+'-return"}' for n in labels)+'};')
        source.write_text(text,encoding='utf8')
        old=str(Path(game['outputDirectory'])/obj);replacement[old]=compile_old(game,old,source,gd/obj,gd)
    oldHook=game['startupObserver']['hookObject']['path'];hook=gd/'native-boundaries244.o';replacement[oldHook]=compile_old(game,str(Path(game['outputDirectory'])/'game-graphics.o'),HERE/'game244/native_boundaries.c',hook,gd)
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    link[1:1]=['--wrap='+n for n in WRAPS[9:]]
    command(link,'link-real-game244-observed-window-and-wsi')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(HERE/'game244/build.py'),bind(HERE/'game244/contract.py'),component['source'],component['boundarySource'],component['windowBoundarySource'],bind(HERE/'game242/native_boundaries.c'),bind(HERE/'game244/prepare.py')]
    report('minecraft263-game-build-v244.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline243=bind(gp),preflight=preflight,packaged=packaged,startupObserver=dict(component=bind(cp),jar=component['jar'],baselineJar=component['baselineJar'],hookObject=bind(hook),wrapSymbols=WRAPS,gameDeadlineAdded=False),earlyPreflightContract=contract,physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];source=fd/(key+'.cpp');source.write_bytes(Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp')).read_bytes())
        dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,fd);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev244.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend244-preserve-runtime-and-account-contract')
    report('alilauncher-dev244-build-v1.json',dict(front,version='2.44',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game244/build.py')],commands=commands,baseline243=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v244.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
