"""AliLauncher by AliHashemYT. Add genuine checked Java25 realpath0.

Reuse exact2.38 providers/classpath/preflight and isolate the new native bridge.
Never edit the saved VM, prior executables, old sources or game/user files.
"""
import json,re,shutil,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v238.json';fp=ROOT/'artifacts/alilauncher-dev238-build-v1.json'
    game=json.loads(gp.read_text(encoding='utf8'));front=json.loads(fp.read_text(encoding='utf8'))
    for r in [game['executable'],front['executable'],game['image'],front['observerJar'],*game['sources'],*front['sources']]:assert bind(r['path'])==r
    out=output('alilauncher-dev239');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();gid='alilauncher-minecraft263-v239-'+uuid.uuid4().hex[:16];fid='alilauncher-dev239-'+uuid.uuid4().hex[:16]
    for name in ['java25_identity.h','sdl_probe_identity.h','early.h']:(gd/name).write_text((Path(game['outputDirectory'])/name).read_text(encoding='utf8').replace(game['buildId'],gid).replace('0.18','0.19'),encoding='utf8')
    (fd/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+fid+'"\n',encoding='utf8')
    def command(c,label):
        c=list(map(str,c));execution=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');execution=[c[0],'@'+str(rsp)]
        r=run(execution,out,label,600);r['command']=c;commands.append(r);assert not r['exitCode'],r['log']['path'];return r
    def compile_old(build,old,source,dest,includes=[]):
        c=list(next(r['command'] for r in build['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old))
        c[1:1]=sum((['-I',str(p)] for p in includes),[]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    objects=list(game['objects']);oldTable=next(r for r in objects if Path(r['path']).name=='builtin-table.o')
    tableSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='builtin-table.cpp'))
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));headers=Path(image['directory'])/'native-headers'
    header=headers/'sun_nio_fs_UnixNativeDispatcher.h';assert re.search(r'Method:\s*realpath0\s*\* Signature:\s*\(J\)\[B',header.read_text(encoding='utf8'))
    symbols=set(re.findall(r'__asm__\("([^"]+)"\)',tableSource.read_text(encoding='utf8')));symbol='Java_sun_nio_fs_UnixNativeDispatcher_realpath0';assert symbol not in symbols;symbols=sorted(symbols|{symbol});assert len(symbols)<4096
    table=gd/'builtin-table.cpp';table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+n+'");\n' for i,n in enumerate(symbols))+'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+n+'",&f'+str(i)+'},\n' for i,n in enumerate(symbols))+'};\nextern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}\n',encoding='utf8')
    extra=[]
    for name in ['realpath','realpath_jni']:
        source=ROOT/'native/nio-realpath-v1'/(name+'.cpp');dest=gd/(name+'239.o');compile_old(game,oldTable['path'],source,dest,[gd,headers,ROOT/'native/nio-realpath-v1']);extra.append(bind(dest))
    oldArchive=next(p for p in game['linkCommand'] if Path(p).name=='libjava25-game238-bootstrap.a');archive=gd/'libjava25-game239-bootstrap.a';shutil.copyfile(oldArchive,archive);command([LLVM/'llvm-ar.exe','r',archive,*[r['path'] for r in extra]],'add-checked-realpath-to-private-bootstrap')
    replacement={}
    for oldName in ['game-main.o','builtin-table.o','game-graphics.o']:
        old=next((r['path'] for r in objects if Path(r['path']).name==oldName),str(Path(game['outputDirectory'])/oldName))
        name={'game-main.o':'game_main.cpp','builtin-table.o':'builtin-table.cpp','game-graphics.o':'game-graphics.c'}[oldName]
        if oldName=='builtin-table.o':source=table
        else:
            previous=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name));source=gd/name;source.write_text(previous.read_text(encoding='utf8').replace('0.18','0.19'),encoding='utf8')
        replacement[old]=compile_old(game,old,source,gd/oldName,[gd])
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in {**replacement,oldArchive:str(archive)}.items():assert link.count(old)==1,old;link[link.index(old)]=new
    command(link,'link-real-game239-with-retained-graphics-and-Java25')
    generated={'game_main.cpp','builtin-table.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(header),bind(ROOT/'native/nio-realpath-v1/realpath.h'),bind(HERE/'game239/build.py')]
    bootstrap=json.loads((ROOT/'artifacts/minecraft263-bootstrap-v238.json').read_text(encoding='utf8'))
    realpath=dict(archive=bind(archive),baselineArchive=bind(oldArchive),objects=extra,descriptor='(J)[B',everyPrefixChecked=True,symlinksSupported=False)
    report('minecraft263-bootstrap-v239.json',dict(bootstrap,archive=bind(archive),baseline238=bind(ROOT/'artifacts/minecraft263-bootstrap-v238.json'),sources=sourceRows,realpathProvider=realpath))
    newGame=dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in objects],sources=sourceRows,commands=commands[:],linkCommand=link,baseline238=bind(gp),bootstrapProvider=bind(ROOT/'artifacts/minecraft263-bootstrap-v239.json'),realpathProvider=realpath,physicalPs4Tested=False,titleScreenVerified=False)
    report('minecraft263-game-build-v239.json',newGame)
    # Recompile only the two frontend identity-bearing native objects; its
    # session bridge, all15 inputs, account storage and game17 body stay intact.
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];origin=Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp'));source=fd/(key+'.cpp');shutil.copyfile(origin,source);dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,[fd]);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev239.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend239-with-preserved-account-and-preflight')
    newFront=dict(front,version='2.39',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game239/build.py')],commands=commands,baseline238=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v239.json'),physicalPs4Tested=False)
    report('alilauncher-dev239-build-v1.json',newFront)
if __name__=='__main__':main()
