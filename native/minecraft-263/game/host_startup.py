"""Real upstream client compatibility run on Windows, explicitly official demo.

AliLauncher — created and maintained by AliHashemYT. A host-only demo identity
does not represent ownership, full-game authentication or any PS4 test result.
All game data is fresh and isolated from user saves and console accounts.
"""
import argparse,hashlib,json,os,subprocess,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from fetch_official import fetch

def main():
    p=argparse.ArgumentParser();p.add_argument('--official-demo-compatibility-test',action='store_true');p.add_argument('--limit-modules');p.add_argument('--seconds',type=int,default=150);p.add_argument('--report-name',default='minecraft263-host-demo-v1.json');a=p.parse_args()
    if not a.official_demo_compatibility_test:raise ValueError('Explicit official demo selection required; not a licensed launch')
    out=output('minecraft263-host-demo');natives=out/'windows-natives';natives.mkdir();game=out/'fresh-demo-game';game.mkdir()
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'))
    assert content['assetsFetched'];meta=json.loads(Path(content['metadata']['path']).read_text(encoding='utf8'))
    nativeRows=[]
    for row in meta['libraries']:
        parts=row['name'].split(':')
        if len(parts)!=4 or parts[3]!='natives-windows':continue
        descriptor=row['downloads']['artifact'];jar=out/(parts[1]+'-'+parts[2]+'-windows.jar');nativeRows.append(fetch(descriptor,jar))
        with zipfile.ZipFile(jar) as z:
            for name in z.namelist():
                if not name.lower().endswith('.dll'):continue
                target=natives/Path(name).name;data=z.read(name)
                if target.exists():assert target.read_bytes()==data
                else:target.write_bytes(data)
    env=dict(os.environ)
    for k in ['JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']:env.pop(k,None)
    env['PATH']=str(natives)+os.pathsep+env.get('PATH','')
    args=[str(JDK/'java.exe'),'-Xms256m','-Xmx1536m','--enable-native-access=ALL-UNNAMED','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','-Djava.library.path='+str(natives),'-cp',os.pathsep.join(content['classpath']),content['mainClass'],'--version','26.3','--versionType','release','--gameDir',str(game),'--assetsDir',str(Path(content['directory'])/'assets'),'--assetIndex','34','--width','1280','--height','720','--graphicsBackend','vulkan','--demo','--username','DemoPlayer','--accessToken','0','--uuid','00000000000000000000000000000000']
    if a.limit_modules:args[1:1]=['--limit-modules',a.limit_modules]
    # Explicit demo mode uses no Microsoft account and no console credential.
    log=out/'real-client.log'
    with log.open('w',encoding='utf8') as f:
        proc=subprocess.Popen(args,cwd=game,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:code=proc.wait(timeout=a.seconds);timed=False
        except subprocess.TimeoutExpired:proc.terminate();code=proc.wait(timeout=30);timed=True
    result=dict(schema=1,status='host_actual_client_run_completed',outputDirectory=str(out),officialDemoOnly=True,licensedAccountTest=False,consoleAccountsRead=False,originalWorldsRead=False,ps4Executed=False,natives=nativeRows,exitCode=code,boundedHostTestEnded=timed,log=bind(log),mainClass=content['mainClass'])
    result['limitedModules']=a.limit_modules
    report(a.report_name,result);print('HOST_CLIENT_LOG',log,flush=True)
if __name__=='__main__':main()
