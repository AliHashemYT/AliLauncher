"""AliLauncher â€” created and maintained by AliHashemYT.

Replace unsupported native cwd checks with the existing checked path anchor.
Preserve all 61 boot inputs and the bounded Java exception reporter.
"""
import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from contract import unified_header,verify,advance_markers

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v247.json';fp=ROOT/'artifacts/alilauncher-dev247-build-v1.json'
    game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'))
    for row in [game['executable'],front['executable'],*game['sources'],*front['sources']]:assert bind(row['path'])==row
    host=json.loads((ROOT/'artifacts/minecraft263-host-checks-v248.json').read_text(encoding='utf8'))
    for key in ['upstreamSource','upstreamHeader','upstreamLicense','productionHelper']:assert bind(host[key]['path'])==host[key]
    compatInclude=Path(host['upstreamHeader']['path']).parent
    out=output('alilauncher-dev248');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gid='alilauncher-minecraft263-v248-'+uuid.uuid4().hex[:16];fid='alilauncher-dev248-'+uuid.uuid4().hex[:16]
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:
        text=advance_markers((Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid))
        if name=='java25_identity.h':text=unified_header(text,game['preflight'])
        (gd/name).write_text(text,encoding='utf8')
    contract=verify(gd/'java25_identity.h',game)
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path']
    def compile_old(build,old,source,dest,include):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old))
        c[1:1]=['-I',str(include),'-I',str(HERE/'game248'),'-I',str(compatInclude)];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    replacement={}
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        source=gd/name;origin=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name))
        text=advance_markers(origin.read_text(encoding='utf8')).replace('hash-major69-probe','hash-game-boot-jar')
        if name=='game_main.cpp':
            import re
            text,count=re.subn(r'"-Djava.class.path=[^"\n]+"',lambda _:'"-Djava.class.path='+':'.join(game['classpath'])+'"',text);assert count==1
            assert 'datafixerupper/10.0.21/datafixerupper-10.0.21.jar' in text and 'datafixerupper/10.0.22/' not in text
            assert text.count('ali247_startup_paths(ali263_game_directory())')==1
            text=text.replace('ali247_startup_paths(ali263_game_directory())','ali248_startup_paths(ali263_game_directory(),event)').replace('startup-working-directory-and-logs','startup-virtual-anchor-and-logs')
        source.write_text(text,encoding='utf8')
        old=str(Path(game['outputDirectory'])/obj);replacement[old]=compile_old(game,old,source,gd/obj,gd)
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-real-game248-unified-preflight')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h','startup_paths.hpp'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(HERE/'game248/build.py'),bind(HERE/'game248/contract.py'),bind(HERE/'game248/startup_paths.hpp'),host['upstreamHeader'],host['upstreamSource']]
    report('minecraft263-game-build-v248.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline247=bind(gp),earlyPreflightContract=contract,virtualAnchorHostProof=bind(ROOT/'artifacts/minecraft263-host-checks-v248.json'),all61InputFilesUnchanged=True,osCwdRequired=False,physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];source=fd/(key+'.cpp');source.write_bytes(Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp')).read_bytes())
        dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,fd);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev248.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend248-preserve-runtime-and-account-contract')
    report('alilauncher-dev248-build-v1.json',dict(front,version='2.48',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game248/build.py')],commands=commands,baseline247=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v248.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
