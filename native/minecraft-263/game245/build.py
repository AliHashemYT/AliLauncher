"""AliLauncher — created and maintained by AliHashemYT.

Add missing genuine Java25 networking and expose public discovery failures.
Derive early image/JAR pins from the same 61-row contract used by full preflight.
"""
import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from contract import unified_header,verify,advance_markers

def main():
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    gp=ROOT/'artifacts/minecraft263-game-build-v244.json';fp=ROOT/'artifacts/alilauncher-dev244-build-v1.json'
    game=json.loads(gp.read_text());front=json.loads(fp.read_text())
    for row in [game['executable'],front['executable'],*game['sources'],*front['sources']]:assert bind(row['path'])==row
    cp=ROOT/'artifacts/minecraft263-observer-components-v245.json';component=json.loads(cp.read_text(encoding='utf8'))
    np=ROOT/'artifacts/minecraft263-network-components-v245.json';network=json.loads(np.read_text(encoding='utf8'))
    assert bind(network['archive']['path'])==network['archive'] and network['allUpstreamBodiesMatchedPinnedArchive']
    target='/app0/game263/boot.jar';assert next(r['file'] for r in game['preflight'] if r['target']==target)==component['baselineJar']
    preflight=[dict(r,file=component['jar']) if r['target']==target else r for r in game['preflight']]
    packaged=[dict(r,file=component['jar']) if r['target']=='game263/boot.jar' else r for r in game['packaged']]
    out=output('alilauncher-dev245');gd=out/'game';fd=out/'frontend';gd.mkdir();fd.mkdir();commands=[];sources=[]
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    gid='alilauncher-minecraft263-v245-'+uuid.uuid4().hex[:16];fid='alilauncher-dev245-'+uuid.uuid4().hex[:16]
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
        c[1:1]=['-I',str(include),'-I',str(ROOT/'native/dns-policy-v1'),'-I',str(ROOT/'native/network-prerequisites-v4')];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);command(c,'compile-'+dest.stem);sources.append(bind(source));return str(dest)
    replacement={}
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        source=gd/name;origin=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name==name))
        text=advance_markers(origin.read_text(encoding='utf8')).replace('hash-major69-probe','hash-game-boot-jar')
        if name=='game_main.cpp':
            import re
            text,count=re.subn(r'"-Djava.class.path=[^"\n]+"',lambda _:'"-Djava.class.path='+':'.join(game['classpath'])+'"',text);assert count==1
            assert 'datafixerupper/10.0.21/datafixerupper-10.0.21.jar' in text and 'datafixerupper/10.0.22/' not in text
        if name=='game_main.cpp':
            text='#include "native_net.hpp"\n#include "app_dns.h"\n'+text
            anchor='void* worker(void*){';assert text.count(anchor)==1
            text=text.replace(anchor,'static Ps4NetSetup ali245_network;\nstatic void ali245_network_stage(const char*s){event(s,0); }\n'+anchor)
            anchor='    code=ps4jvm_register_compiled_java();';assert text.count(anchor)==1
            text=text.replace(anchor,'    code=ps4java_net_acquire(ali245_network,ali245_network_stage);event("native-network-acquire",code);if(code)goto done;\n    code=ps4java_dns_configure("192.168.1.1",nullptr,ali245_network_stage);event("application-dns-configure",code);if(code)goto done;\n'+anchor)
            anchor='        "-Dsun.nio.fs.chdirAllowed=true",';assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'\n        "-Djava.net.preferIPv4Stack=true","-Dps4java.dns.server=192.168.1.1",')
            text=text.replace('JavaVMOption options[48]={};','JavaVMOption options[48]={};static_assert(sizeof(strings)/sizeof(strings[0])+5<=sizeof(options)/sizeof(options[0]),"VM option capacity");')
            anchor='jstring directory=env->NewStringUTF(ali263_game_directory());';assert text.count(anchor)==1
            gate='{jclass network=env->FindClass("org/alilauncher/port263/NetworkStartup245");code=checkException(env,"public-discovery-class");if(!code&&!network)code=EPROTO;if(!code){jmethodID verify=env->GetStaticMethodID(network,"verify","()I");code=checkException(env,"public-discovery-method");if(!code&&!verify)code=EPROTO;if(!code){event("public-discovery-begin",0);jint outcome=env->CallStaticIntMethod(network,verify);code=checkException(env,"public-discovery-failed");event("public-discovery-transport-result",code?code:outcome);if(!code&&outcome!=0&&outcome!=1)code=EPROTO;event("public-discovery-return",code);}}}if(!code){'
            text=text.replace(anchor,gate+anchor)
            anchor='event("actual-Minecraft-bootstrap-return",code);}}';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'}')
            anchor='    summary(false);';assert text.count(anchor)==1
            text=text.replace(anchor,'    ps4java_net_release(ali245_network,ali245_network_stage);\n'+anchor)
        source.write_text(text,encoding='utf8')
        old=str(Path(game['outputDirectory'])/obj);replacement[old]=compile_old(game,old,source,gd/obj,gd)
    import re,shutil
    oldTable=next(r for r in game['objects'] if Path(r['path']).name=='builtin-table.o')
    oldTableSource=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='builtin-table.cpp'))
    symbols=set(re.findall(r'__asm__\("([^"]+)"\)',oldTableSource.read_text(encoding='utf8')));oldSymbols=set(symbols);symbols=sorted(symbols|set(network['symbols']));assert len(symbols)<4096
    table=gd/'builtin-table.cpp';table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+n+'");\n' for i,n in enumerate(symbols))+'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+n+'",&f'+str(i)+'},\n' for i,n in enumerate(symbols))+'};\nextern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}\n',encoding='utf8')
    tableBaseline=json.loads((ROOT/'artifacts/minecraft263-game-build-v239.json').read_text())
    replacement[oldTable['path']]=compile_old(tableBaseline,oldTable['path'],table,gd/'builtin-table.o',gd)
    oldChannels=next(p for p in game['linkCommand'] if Path(p).name=='libjava25-channels.a');channels=gd/'libjava25-channels-network245.a';shutil.copyfile(oldChannels,channels)
    command([LLVM/'llvm-ar.exe','d',channels,'net_initializers.o'],'remove-replaced-minimal-net-initializer')
    command([LLVM/'llvm-ar.exe','r',channels,*[r['object']['path'] for r in network['units']]],'merge-genuine-Java25-network-closure')
    dns=gd/'application-dns245.o';compile_old(tableBaseline,oldTable['path'],ROOT/'native/dns-policy-v1/app_dns.cpp',dns,gd)
    link=list(game['linkCommand']);elf=gd/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    assert link.count(oldChannels)==1;link[link.index(oldChannels)]=str(channels)
    link.insert(link.index('--start-group'),str(dns));link[1:1]=['--wrap=getaddrinfo','--wrap=sceNetGetDnsInfo'];link.insert(link.index('-lkernel'),'-lSceNet')
    command(link,'link-real-game245-with-Java25-network-and-preserved-renderer')
    generated={'game_main.cpp','game-graphics.c','java25_identity.h','sdl_probe_identity.h','early.h','builtin-table.cpp'}
    sourceRows=[*[r for r in game['sources'] if Path(r['path']).name not in generated],*sources,*[bind(gd/n) for n in ['java25_identity.h','sdl_probe_identity.h','early.h']],bind(HERE/'game245/build.py'),bind(HERE/'game245/contract.py'),component['source'],bind(ROOT/'native/network-prerequisites-v4/native_net.hpp'),bind(ROOT/'native/dns-policy-v1/app_dns.h'),bind(HERE/'game245/components.py'),*[u['source'] for u in network['units']],bind(ROOT/'native/nio-tcp-v1/socket_abi.h'),bind(ROOT/'native/nio-selector-v1/orbis_event.h')]
    report('minecraft263-game-build-v245.json',dict(game,buildId=gid,sourceCommit=commit,outputDirectory=str(gd),executable=bind(elf),objects=[bind(replacement.get(r['path'],r['path'])) for r in game['objects']],sources=sourceRows,commands=commands[:],linkCommand=link,baseline244=bind(gp),preflight=preflight,packaged=packaged,startupObserver=dict(game['startupObserver'],component=bind(cp),jar=component['jar'],baselineJar=component['baselineJar'],retainedObserverClass='org.alilauncher.port263.StartupObserver244'),earlyPreflightContract=contract,networkProvider=dict(component=bind(np),archive=bind(channels),baselineChannels=bind(oldChannels),dnsObject=bind(dns),symbols=network['symbols'],addedRegistrySymbols=sorted(set(symbols)-oldSymbols),java17VmObjectsReused=False,tlsValidationDisabled=False),physicalPs4Tested=False,titleScreenVerified=False))
    replacement={};frontSources=[];fo=dict(front['objects'])
    for key in ['launcher_auth_handoff','launcher_platform']:
        old=fo[key]['path'];source=fd/(key+'.cpp');source.write_bytes(Path(next(r['path'] for r in front['sources'] if Path(r['path']).name==key+'.cpp')).read_bytes())
        dest=fd/(key+'.o');replacement[old]=compile_old(front,old,source,dest,fd);fo[key]=bind(dest);frontSources.append(bind(source))
    link=list(next(r['command'] for r in front['commands'] if '-pie' in r['command'] and Path(r['command'][r['command'].index('-o')+1]).name.startswith('alilauncher-')));elf=fd/'alilauncher-dev245.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacement.items():assert link.count(old)==1;link[link.index(old)]=new
    command(link,'link-frontend245-preserve-runtime-and-account-contract')
    report('alilauncher-dev245-build-v1.json',dict(front,version='2.45',buildId=fid,sourceCommit=commit,outputDirectory=str(fd),executable=bind(elf),objects=fo,sources=[*[r for r in front['sources'] if Path(r['path']).name not in ['launcher_platform.cpp','launcher_auth_handoff.cpp','identity.h']],*frontSources,bind(fd/'identity.h'),bind(HERE/'game245/build.py')],commands=commands,baseline244=bind(fp),game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v245.json'),physicalPs4Tested=False))
if __name__=='__main__':main()
