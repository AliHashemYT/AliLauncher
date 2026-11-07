"""AliLauncher by AliHashemYT: repair real26.3 Java25 JCE bootstrap config.

All existing61 native/game inputs stay pinned. New standard security-policy
files join the same generated contract, including the early native aliases.
"""
from pathlib import Path
from datetime import datetime,timezone
import json,re,shutil,subprocess,sys,uuid
from security_policy import ROOT,install
sys.path.insert(0,str(ROOT/'native/minecraft-263'))
from common import bind,run,LLVM

def main():
    gp=ROOT/'artifacts/minecraft263-game-build-v248.json';game=json.loads(gp.read_text(encoding='utf8'))
    for row in [game['executable'],*game['sources']]:assert bind(row['path'])==row
    reference=json.loads((ROOT/'artifacts/java25-security-policy251-reference.json').read_text());assert reference['missingPolicyReproduced'] and reference['standardJsseInitialized'] and not reference['trustValidationDisabled']
    out=Path('G:/OrbisCraft-Builds/minecraft263-game251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    original=Path(game['outputDirectory']);image=out/'image';shutil.copytree(game['imageDirectory'],image)
    policies=install(image);assert bind(image/'lib/modules')['sha256']==game['image']['sha256']
    preflight=list(game['preflight'])
    for row in [*policies,*[dict(relative=name,path=str(image/name))for name in ['conf/security/java.security','lib/security/cacerts','lib/tzdb.dat']]]:
        target='/app0/jre25/'+row['relative'];assert target not in {r['target']for r in preflight};preflight.append(dict(target=target,file=bind(row['path'])))
    identity='alilauncher-minecraft263-v251-'+uuid.uuid4().hex[:16]
    header=(original/'java25_identity.h').read_text(encoding='utf8').replace(game['buildId'],identity)
    table='static const GameInput game_inputs[]={\n'+''.join('{"'+r['target']+'",'+str(r['file']['bytes'])+'ULL,"'+r['file']['sha256']+'"},\n'for r in preflight)+'};'
    header,count=re.subn(r'static const GameInput game_inputs\[\]=\{.*?\};',lambda _:table,header,flags=re.S);assert count==1
    assert len(preflight)==70 and len(re.findall(r'\{"/[^"\n]+",\d+ULL,"[0-9a-f]{64}"\},',header))==70
    for field,target in [('IMAGE','/app0/jre25/lib/modules'),('JAR','/app0/game263/boot.jar')]:
        index=next(n for n,r in enumerate(preflight)if r['target']==target)
        for key,member in [('BYTES','bytes'),('SHA','sha')]:assert f'#define ALI25_{field}_{key} (game_inputs[{index}].{member})' in header
    (out/'java25_identity.h').write_text(header,encoding='utf8')
    for name in ['sdl_probe_identity.h','early.h']:
        text=(original/name).read_text(encoding='utf8').replace(game['buildId'],identity).replace(r'\"appVersion\":\"0.28\"',r'\"appVersion\":\"0.29\"');(out/name).write_text(text,encoding='utf8')
    commands=[];replacements={};sources=[]
    for name,obj in [('game_main.cpp','game-main.o'),('game-graphics.c','game-graphics.o')]:
        src=next(Path(r['path'])for r in game['sources']if Path(r['path']).name==name)
        text=src.read_text(encoding='utf8').replace(r'\"appVersion\":\"0.28\"',r'\"appVersion\":\"0.29\"')
        dest=out/name;dest.write_text(text,encoding='utf8');oldObj=str(original/obj)
        command=list(next(r['command']for r in game['commands']if '-c'in r['command']and r['command'][r['command'].index('-o')+1]==oldObj))
        command[1:1]=['-I',str(out)];command[command.index('-c')+1]=str(dest);command[command.index('-o')+1]=str(out/obj)
        result=run(command,out,'compile-'+obj,300);commands.append(result);assert not result['exitCode'],result['log']['path'];replacements[oldObj]=str(out/obj);sources.append(bind(dest))
    link=list(game['linkCommand']);elf=out/'game263.elf';link[link.index('-o')+1]=str(elf)
    for old,new in replacements.items():assert link.count(old)==1;link[link.index(old)]=new
    rsp=out/'link.rsp';rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"'for s in link[1:]),encoding='utf8')
    result=run([link[0],'@'+str(rsp)],out,'strict-real-game251-native-link',600);result['command']=link;commands.append(result);assert not result['exitCode'],result['log']['path']
    names={'game_main.cpp','game-graphics.c','java25_identity.h','early.h','sdl_probe_identity.h'}
    recipe=dict(game,buildId=identity,sourceCommit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),outputDirectory=str(out),executable=bind(elf),imageDirectory=str(image),image=bind(image/'lib/modules'),preflight=preflight,
        sources=[*[r for r in game['sources']if Path(r['path']).name not in names],*sources,*[bind(out/n)for n in names if (out/n).is_file()],bind(Path(__file__)),bind(Path(__file__).with_name('security_policy.py'))],objects=[bind(replacements.get(r['path'],r['path']))for r in game['objects']],linkCommand=link,commands=commands,baseline248=bind(gp),standardSecurityPolicyFiles=policies,securityClassesPatched=False,tlsValidationWeakened=False,earlyPreflightContract=dict(inputs=70,earlyAliasesUseSameInputTable=True),physicalPs4Tested=False,titleScreenVerified=False)
    target=ROOT/'artifacts/minecraft263-game-build-v251.json';target.write_text(json.dumps(recipe,indent=2)+'\n',encoding='utf8');print(target)
if __name__=='__main__':main()
