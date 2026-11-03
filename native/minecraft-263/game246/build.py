"""AliLauncher — created and maintained by AliHashemYT.

Rebuild the generated callable registry; retain the genuine Java25 network port,
production registry validator, renderer, boot JAR, and all 61 input pins.
"""
import json,re,shutil,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from contract import unified_header,verify,advance_markers

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v245.json';fp=ROOT/'artifacts/alilauncher-dev245-build-v1.json'
    game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'))
    for row in [game['executable'],front['executable'],*game['sources'],*front['sources']]:assert bind(row['path'])==row
    np=ROOT/'artifacts/minecraft263-network-components-v246.json';network=json.loads(np.read_text(encoding='utf8'))
    regression=json.loads((ROOT/'artifacts/minecraft263-host-checks-v246.json').read_text(encoding='utf8'))
    assert regression['corrected2685EntryRegistryAccepted'] and not regression['productionValidatorModified']
    out=output('alilauncher-dev246');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gid='alilauncher-minecraft263-v246-'+uuid.uuid4().hex[:16];fid='alilauncher-dev246-'+uuid.uuid4().hex[:16]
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
        c[1:1]=['-I',str(include)];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest)
        command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    replacement={}
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        source=gd/name;origin=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name))
        text=advance_markers(origin.read_text(encoding='utf8'))
        if name=='game_main.cpp':
            assert re.search(r'"-Djava.class.path=([^"\n]+)"',text)[1].split(':')==game['classpath']
            assert text.count('ps4java_net_acquire(')==1 and text.count('NetworkStartup245')==1
        source.write_text(text,encoding='utf8')
        old=str(Path(game['outputDirectory'])/obj);replacement[old]=compile_old(game,old,source,gd/obj,gd)
    oldTable=next(r for r in game['objects'] if Path(r['path']).name=='builtin-table.o')
    oldTableSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='builtin-table.cpp'))
    oldSymbols=sorted(set(re.findall(r'__asm__\("([^"]+)"\)',oldTableSource.read_text(encoding='utf8'))))
    symbols=[n for n in oldSymbols if n!='JNI_OnLoad_dynamic_net']
    assert len(oldSymbols)==2686 and len(symbols)==2685 and set(network['symbols'])<=set(symbols)
    table=gd/'builtin-table.cpp'
    table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+n+'");\n' for i,n in enumerate(symbols))+'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+n+'",&f'+str(i)+'},\n' for i,n in enumerate(symbols))+'};\nextern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}\n',encoding='utf8')
    replacement[oldTable['path']]=compile_old(game,oldTable['path'],table,gd/'builtin-table.o',gd)
    previousChannels=game['networkProvider']['archive'];assert bind(previousChannels['path'])==previousChannels
    channels=gd/'libjava25-channels-network246.a';shutil.copyfile(previousChannels['path'],channels)
    netUtil=next(u for u in network['units'] if Path(u['source']['path']).name=='net_util.c')
    command([LLVM/'llvm-ar.exe','r',channels,netUtil['object']['path']],'replace-only-checked-network-initializer')
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    assert link.count(previousChannels['path'])==1;link[link.index(previousChannels['path'])]=str(channels)
    command(link,'link-real-game246-callable-registry-fix')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h','builtin-table.cpp'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated|{'net_util.c'}],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(HERE/'game246/build.py'),bind(HERE/'game246/contract.py'),bind(HERE/'game246/components.py'),netUtil['source'],network['onloadAdapter']]
    old244=json.loads((ROOT/'artifacts/minecraft263-game-build-v244.json').read_text(encoding='utf8'))
    original=set(re.findall(r'__asm__\("([^"]+)"\)',Path(next(r['path'] for r in old244['sources'] if Path(r['path']).name=='builtin-table.cpp')).read_text(encoding='utf8')))
    assert original<=set(symbols)
    report('minecraft263-game-build-v246.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline245=bind(gp),earlyPreflightContract=contract,networkProvider=dict(game['networkProvider'],component=bind(np),archive=bind(channels),symbols=network['symbols'],addedRegistrySymbols=sorted(set(symbols)-original),excludedStaticBuildHelpers=['JNI_OnLoad_dynamic_net'],baseline245Channels=previousChannels,initializerVersionResultCorrected=True),productionRegistryRegression=bind(ROOT/'artifacts/minecraft263-host-checks-v246.json'),physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];source=fd/(key+'.cpp');source.write_bytes(Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp')).read_bytes())
        dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,fd);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev246.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend246-preserve-runtime-and-account-contract')
    report('alilauncher-dev246-build-v1.json',dict(front,version='2.46',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game246/build.py')],commands=commands,baseline245=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v246.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
