"""AliLauncher by AliHashemYT: private2.35 adds an isolated actual26.3 route.

The2.34 source-built bridge/provider receipts remain explicit inherited inputs.
Java17 game/session bodies are unchanged; their15 hashes are regenerated.
"""
import json,os,re,shutil,subprocess,sys,uuid,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('alilauncher-dev235');commands=[];sources=[];changes={}
    oldPath=Path('G:/OrbisCraft-Builds/dev234/build-001/build.json');old=json.loads(oldPath.read_text(encoding='utf8'));oldPackage=json.loads(Path('G:/OrbisCraft-Builds/dev234/package-001/package.json').read_text(encoding='utf8'))
    assert bind(old['executable']['path'])==old['executable'] and bind(oldPackage['package']['path'])==oldPackage['package']
    assert bind(old['observerJar']['path'])==old['observerJar'];game=json.loads((ROOT/'artifacts/minecraft263-game-build-v1.json').read_text(encoding='utf8'))
    identity='alilauncher-dev235-'+uuid.uuid4().hex[:16];(out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+identity+'"\n',encoding='utf8')
    def checked(c,label,timeout=600):
        c=list(map(str,c));actual=c
        if '-pie' in c:
            rsp=out/(label+'.rsp');rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c[1:]),encoding='utf8');actual=[c[0],'@'+str(rsp)]
        r=run(actual,out,label,timeout);r['command']=c;commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        return r
    def once(t,a,b):assert t.count(a)==1,a;return t.replace(a,b,1)
    # Source-level account hook follows the existing real ownership check.
    account=(ROOT/'native/launcher-v231/auth/LauncherAccount.java').read_text(encoding='utf8')
    account=once(account,'org.ps4java.services.OfficialGameInstall.ensure(directory,ui);return 0;',
        'org.ps4java.services.OfficialGameInstall.ensure(directory,ui);try{org.ps4java.services.Official263Install.ensure(directory,ui);}catch(Exception experimental){System.err.println("EXPERIMENTAL263_INSTALL_INCOMPLETE type="+experimental.getClass().getName());ui.stage("26.3 install incomplete; existing game versions remain available. Verified downloads retained.");}return 0;')
    accountSource=out/'LauncherAccount.java';accountSource.write_text(account,encoding='utf8');classes=out/'bridge-classes'
    host17=ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe'
    checked([host17,'--release','17','-encoding','UTF-8','-cp',old['observerJar']['path'],'-d',classes,accountSource,HERE/'game/Official263Install.java'],'compile-ownership-gated-official-installer')
    bridge=out/'ps4-real-minecraft-launch.jar'
    with zipfile.ZipFile(old['observerJar']['path']) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    altered=[]
    for p in classes.rglob('*.class'):name=p.relative_to(classes).as_posix();entries[name]=p.read_bytes();altered.append(name)
    assert all(n.startswith(('org/ps4java/auth/LauncherAccount','org/ps4java/services/Official263Install')) for n in altered)
    with zipfile.ZipFile(bridge,'x',zipfile.ZIP_STORED) as z:
        for n,b in sorted(entries.items()):i=zipfile.ZipInfo(n,(2026,11,2,0,0,0));z.writestr(i,b)
    # Every auth/storage/network/game-engine class outside this explicit hook
    # remains byte-identical to the physically accepted2.34 source-built bridge.
    objects=dict(old['objects'])
    platform=(ROOT/'native/launcher-v231/core/platform.cpp').read_text(encoding='utf8')
    anchor='extern "C" int orbiscraft_exec_game(void){'
    platform=once(platform,anchor,'extern "C" int orbiscraft_handoff_exec_target(const char*);\n'+anchor)
    platform=once(platform,'c=orbiscraft_handoff_exec();event("game_loadexec_returned",c);','c=!strcmp(selected.minecraft,"26.3")?orbiscraft_handoff_exec_target("/app0/game263.bin"):orbiscraft_handoff_exec();event("game_loadexec_returned",c);')
    # A leftover experimental ticket must never enter Java17 or its game path.
    platform=once(platform,'{selected=store.items[i];selectedHeap=selected.heap;', '{selected=store.items[i];if(!strcmp(selected.minecraft,"26.3")){event("experimental263_ticket_rejected_in_Java17",ENOTSUP);lc_release(&store);return 0;}selectedHeap=selected.heap;')
    seed='''static int seed263(){
 for(int i=0;i<store.count;i++)if(!strcmp(store.items[i].minecraft,"26.3")&&!strcmp(store.items[i].loader,"vanilla")){struct stat st={};std::string marker=std::string(ROOT)+"/instances/"+store.items[i].id+"/port263-instance.ini";if(!lstat(marker.c_str(),&st)&&S_ISREG(st.st_mode))return 0;}
 LcInstance fresh={};int c=lc_create(&store,"Minecraft 26.3 Vanilla","vanilla",1536,&fresh);if(c)return c;
 c=lc_version(&store,&fresh,"26.3","vanilla","");if(!c)c=lc_mode(&store,&fresh,"auto");if(!c){std::string marker=std::string(ROOT)+"/instances/"+fresh.id+"/port263-instance.ini";c=lc_atomic(marker.c_str(),"schema=1\\nminecraft=26.3\\nnativeJava=25\\nfreshProfile=true\\n");}return c;
}
'''
    platform=once(platform,'static bool regular(',seed+'static bool regular(')
    platform=once(platform,'event("catalog_seed_if_absent",seedCatalog());','event("catalog_seed_if_absent",seedCatalog());event("experimental263_profile_seed",seed263());')
    store=(ROOT/'native/launcher-v231/core/store.cpp').read_text(encoding='utf8')
    store=once(store,'int lc_launch_supported(const LcInstance*i){','int lc_launch_supported(const LcInstance*i){\n if(!strcmp(i->minecraft,"26.3")&&!strcmp(i->loader,"vanilla"))return plain("/app0/game263/ready.ini",false)&&plain("/app0/game263.bin",false)&&ident(i->id)&&plain(std::string("/data/ps4java/launcher/v1/instances/")+i->id+"/port263-instance.ini",false)?0:ENOTSUP;')
    store=once(store,'strcpy(v.compatibility,!strcmp(version,"1.20.1")?', 'strcpy(v.compatibility,!strcmp(version,"26.3")&&!strcmp(loader,"vanilla")?"experimental":!strcmp(version,"1.20.1")?')
    handoff=(ROOT/'native/launcher-v231/auth/handoff.cpp').read_text(encoding='utf8')
    handoff=once(handoff,'extern "C" int orbiscraft_handoff_exec(){','extern "C" int orbiscraft_handoff_exec_target(const char* target){\n if(!target||(strcmp(target,"/app0/eboot.bin")&&strcmp(target,"/app0/game263.bin")))return EINVAL;')
    handoff=handoff.replace('sceSystemServiceLoadExec("/app0/eboot.bin",nullptr)','sceSystemServiceLoadExec(target,nullptr)').replace('arguments[]={"/app0/eboot.bin",argument.c_str(),nullptr}','arguments[]={target,argument.c_str(),nullptr}').replace('sceSystemServiceLoadExec("/app0/eboot.bin",arguments)','sceSystemServiceLoadExec(target,arguments)')
    handoff+='\nextern "C" int orbiscraft_handoff_exec(){return orbiscraft_handoff_exec_target("/app0/eboot.bin");}\n'
    for key,text in [('launcher_platform',platform),('launcher_store',store),('launcher_auth_handoff',handoff)]:
        oldObj=old['objects'][key]['path'];original=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-o')+1]==oldObj)
        source=out/(key+'.cpp');source.write_text(text,encoding='utf8');obj=out/(key+'.o');c=list(original);c[1:1]=['-I',str(out)];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(obj);checked(c,'compile-'+key);changes[oldObj]=str(obj);objects[key]=bind(obj);sources.append(bind(source))
    # Keep session body/profile byte-identical and update exactly the bridge row.
    originalDir=Path(old['preflightHeader']['path']).parent
    for name in ['session.cpp','launch_profile.h']:shutil.copyfile(originalDir/name,out/name)
    inputs=[dict(r) for r in old['preflightInputs']];assert len(inputs)==15
    row=next(r for r in inputs if r['path']=='/app0/runtime/ps4-real-minecraft-launch.jar');row.update(bytes=bind(bridge)['bytes'],sha256=bind(bridge)['sha256'])
    text='// AliLauncher by AliHashemYT: all15 actual native game preflight inputs.\n#include "launch_profile.h"\n#define MC_CONFIG_PATH PS4JAVA_MC_CONFIG_PATH\nstruct McInput{const char* path;unsigned long long bytes;const char* sha256;};\nstatic const McInput mc_inputs[]={\n'+''.join('{"'+r['path']+'",'+str(r['bytes'])+'ULL,"'+r['sha256']+'"},\n' for r in inputs)+'};\n'
    (out/'minecraft_inputs.h').write_text(text,encoding='utf8')
    oldSession=old['objects']['session']['path'];c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==oldSession));c[1:1]=['-I',str(out)];c[c.index('-c')+1]=str(out/'session.cpp');c[c.index('-o')+1]=str(out/'session.o');checked(c,'compile-all15-current-preflight');changes[oldSession]=str(out/'session.o');objects['session']=bind(out/'session.o')
    link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'alilauncher-dev235.elf';link[link.index('-o')+1]=str(elf)
    for a,b in changes.items():assert link.count(a)==1;link[link.index(a)]=b
    checked(link,'link-preserved-Java17-launcher-with26-route')
    result=dict(schema=1,version='2.35',buildId=identity,outputDirectory=str(out),sourceCommit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),sourceBranch='experimental/java25',baseline=bind(oldPath),rollback=oldPackage['package'],executable=bind(elf),observerJar=bind(bridge),objects=objects,sources=sources+[bind(p) for p in [accountSource,HERE/'game/Official263Install.java',out/'session.cpp',out/'launch_profile.h',out/'minecraft_inputs.h']],commands=commands,preflightInputs=inputs,bridgeChanges=altered,java17SessionBodyUnchanged=bind(out/'session.cpp')['sha256']==bind(originalDir/'session.cpp')['sha256'],legacyWorldsMigrated=False,accountStorageUnchanged=True,registrationPermissionVerified=False,distributionPermitted=False,physicalPs4Tested=False,game263Build=bind(ROOT/'artifacts/minecraft263-game-build-v1.json'))
    report('alilauncher-dev235-build-v1.json',result)
if __name__=='__main__':main()
