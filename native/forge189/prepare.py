"""Prepare public Forge files and run bounded, credential-free host references.

No PS4 control, Minecraft execution, account authentication or OptiFine downloading occurs.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,subprocess,sys,urllib.parse,urllib.request,uuid,zipfile
import build_adaptation
import build_adaptation_v3

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
def bind(path):return build_adaptation.bind(path)
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
def fetch(pin,cache,filename=None):
    url=pin['url'];u=urllib.parse.urlparse(url)
    if u.scheme!='https' or u.hostname not in {'maven.minecraftforge.net','libraries.minecraft.net'} or u.username or u.query or u.fragment:raise ValueError('Unapproved artifact URL')
    p=cache/(filename or u.path.rsplit('/',1)[-1]);expected=pin['sha256'];size=pin['bytes']
    if p.exists() and p.stat().st_size==size and bind(p)['sha256']==expected:return p
    part=p.with_name(p.name+'.'+uuid.uuid4().hex+'.pending')
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'OrbisCraft-Legacy189/0.1 (native PS4 development)','Accept-Encoding':'identity'})
        with urllib.request.urlopen(req,timeout=30) as source,part.open('xb') as out:
            final=urllib.parse.urlparse(source.url)
            if final.scheme!='https' or final.hostname not in {'maven.minecraftforge.net','libraries.minecraft.net'}:raise ValueError('Unapproved artifact redirect')
            total=0
            while True:
                data=source.read(65536)
                if not data:break
                total+=len(data)
                if total>size:raise ValueError('Oversized artifact')
                out.write(data)
        if total!=size or bind(part)['sha256']!=expected:raise ValueError('Artifact integrity mismatch')
        os.replace(part,p);return p
    finally:
        if part.exists():part.unlink()
def run(command,log,expected=0,marker=None):
    env=os.environ.copy()
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS'):env.pop(key,None)
    result=subprocess.run([str(x) for x in command],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=90,env=env)
    output=result.stdout+result.stderr;log.write_text(output,encoding='utf8')
    if result.returncode!=expected or marker and marker not in output:raise RuntimeError(f'Host reference failed: {log}; exit={result.returncode}')
    return {'commandExecutable':str(command[0]),'exitCode':result.returncode,'log':bind(log),'expectedMarker':marker}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--content-root',type=Path,required=True);parser.add_argument('--cache',type=Path,default=Path('G:/OrbisCraft-Builds/legacy189-forge-audit'));parser.add_argument('--output',type=Path);args=parser.parse_args()
    cache=args.cache.resolve();cache.mkdir(parents=True,exist_ok=True)
    out=args.output or Path('G:/OrbisCraft-Builds/forge189')/('run-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir(parents=True,exist_ok=False)
    lockPath=HERE/'forge189-lock-v3.json';lock=json.loads(lockPath.read_text());installer=fetch(lock['installer'],cache,'installer.jar')
    universalPin=next(p for p in lock['libraries'] if p['coordinate']==lock['coordinate']);universal=cache/Path(universalPin['path']).name
    # Exact official universal is contained in the exact hash-verified installer.
    with zipfile.ZipFile(installer) as z:data=z.read(universal.name)
    if len(data)!=universalPin['bytes'] or hashlib.sha256(data).hexdigest()!=universalPin['sha256']:raise ValueError('Embedded Forge universal differs from pin')
    if not universal.exists() or bind(universal)['sha256']!=universalPin['sha256']:universal.write_bytes(data)
    for pin in lock['libraries']+lock['java17SupportLibraries']:
        if pin['coordinate']!=lock['coordinate'] and pin.get('clientRequired',True):fetch(pin,cache)
    commons=cache/'commons-compress-1.28.0.jar';adapter=build_adaptation_v3.build(universal,commons,out/'adaptation')
    if bind(adapter)['sha256']!=lock['java17Adaptation']['sha256']:raise ValueError('Rebuilt adaptation differs from reviewed pin')
    cachedAdapter=cache/'adaptation/forge17-adaptation.jar';cachedAdapter.parent.mkdir(exist_ok=True)
    if cachedAdapter.resolve()!=adapter.resolve():cachedAdapter.write_bytes(adapter.read_bytes())
    asm=Path('G:/OrbisCraft-Builds/native-launcher-package-2.15/run-20261025T051539716351Z/extracted/uroot/runtime/fabric/asm-9.8.jar');classes=out/'classes';classes.mkdir();jdk=ROOT/'.deps/jdk-17.0.16+8/bin';sources=[ROOT/'native/launcher-v215/services/Json.java',ROOT/'native/launcher-v215/services/TrustedHttps.java']+sorted(HERE.glob('Forge189*.java'))+[HERE/'LegacyClassHeader.java']
    compileResult=run([jdk/'javac.exe','-encoding','UTF-8','-cp',str(cache/'launchwrapper-1.12.jar')+os.pathsep+str(asm),'-d',classes,*sources],out/'compile.log')
    hostcp=str(classes)+os.pathsep+str(asm);java=[jdk/'java.exe','-Xms64m','-Xmx512m','-Dps4java.trustStore='+str(jdk.parent/'lib/security/cacerts')]
    content=run([*java,'-cp',hostcp,'org.ps4java.forge189.Forge189Reference',args.content_root,lockPath,cache],out/'content-reference.log',marker='FORGE189_CONTENT_REFERENCE')
    planPath=args.content_root/'shared/1.8.9/forge-11.15.1.2318/launch-plan.json';plan=json.loads(planPath.read_text())
    logging=args.content_root/plan['officialLoggingConfiguration'];java.append('-Dlog4j.configurationFile='+str(logging))
    cp=os.pathsep.join(str(args.content_root/p) for p in plan['classpath'])
    stock=run([*java,'-cp',cp,'net.minecraft.launchwrapper.Launch'],out/'unisolated-original-loader.log',expected=1,marker='java.lang.ClassCastException')
    original=dict(plan);original['classpath']=[p for p in plan['classpath'] if 'forge17-adaptation.jar' not in p and not any(n in p for n in ['commons-compress/1.28.0','commons-io/2.20.0','commons-lang3/3.18.0'])];originalPlan=out/'authentic-forge-plan-without-pack200-adapter.json';write(originalPlan,original)
    old=run([*java,'-cp',hostcp,'org.ps4java.forge189.Forge189Preflight',args.content_root,originalPlan],out/'isolated-original-pack200-failure.log',expected=1,marker='java.lang.NoClassDefFoundError: java/util/jar/Pack200')
    adapted=run([*java,'-cp',hostcp,'org.ps4java.forge189.Forge189Preflight',args.content_root,planPath],out/'adapted-full-forge-tweaker-reference.log',marker='ALL_CASCADING_TWEAKERS_AND_MINECRAFT_ENTRY_TRANSFORM_PASS_NO_GAME_EXECUTION')
    transport=run([*java,'-cp',hostcp,'org.ps4java.forge189.Forge189HttpsReference',lockPath],out/'production-https-reference.log',marker='FORGE189_PRODUCTION_HTTPS_PC_PASS')
    receipt={'schema':1,'purpose':'Pinned legacy Forge preparation and complete host loader initialization; no Minecraft execution','sources':[bind(p) for p in sorted(HERE.glob('*')) if p.is_file()]+[bind(p) for p in sources if HERE not in p.parents],'lock':bind(lockPath),'build':bind(out/'adaptation/adaptation-receipt.json'),'compile':compileResult,'content':content,'unisolatedOriginalExpectedFailure':stock,'isolatedOriginalExpectedFailure':old,'adaptedHostPreflight':adapted,'productionHttpsPC':transport,'plan':bind(planPath),'contentRoot':str(args.content_root.resolve()),'inventoryCount':len(plan['inventory']),'minecraftStarted':False,'physicalPS4Verified':False,'modsInitialized':False,'optifineDownloaded':False,'remaining':['Actual Orbis LWJGL2 and native integration','Real PS4 title/world/save/audio/LAN and mods','Specific legacy coremods may need narrow Java17 reflection adaptations'],'limitations':['Upstream FML prints nonfatal missing signature data warning for its transformed classes','Host preflight terminates at a dedicated reference target before Minecraft.main; no gameplay success implied']}
    write(out/'receipt.json',receipt);print(json.dumps({'receipt':str(out/'receipt.json'),'plan':str(planPath),'physicalPS4Verified':False}))
if __name__=='__main__':main()
