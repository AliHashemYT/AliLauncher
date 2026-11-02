"""Compile additive launcher over the immutable physical1.83/launcher1.85 engine."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,subprocess,shlex,uuid,zipfile,sys
from common import ROOT,HERE,LLVM,bind
sys.path.insert(0,str(HERE/'fabric'));import patch_recipe
def main():
 revision=sys.argv[1]if len(sys.argv)>1 else 'v1';assert re.fullmatch('v[0-9]+',revision);target=ROOT/('artifacts/native-launcher-build-1.86-'+revision+'.json');assert not target.exists()
 bp=ROOT/'artifacts/native-launcher-build-1.85-v4.json';base=json.loads(bp.read_text());before=Path(base['outputDirectory'])
 seed=json.loads((ROOT/'artifacts/native-fabric-seed-1.86-v2.json').read_text());fabric=Path(seed['packageRoot'])/'runtime/fabric'
 out=Path('H:/PS4-Java-Builds/native-launcher-1.86')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 identity=str(uuid.uuid4());commands=[];objects=dict(base['objects']);sources=[];replace={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 def transform(t):return re.sub(r'(?<![\d.])1\.85(?![\d.])','1.86',t).replace(base['buildId'],identity).replace('v185-','v186-').replace('"v185"','"v186"')
 js=out/'java-source';js.mkdir()
 for row in base['javaSources']:
  p=Path(row['path']);assert bind(p)==row;t=patch_recipe.adapt(p.name,p.read_text())
  if p.name=='RealMinecraftStart.java':
   t=t.replace('if (!required(p, "mode").equals("official-demo") || !required(p, "version").equals("1.20.1"))','if (!required(p, "version").equals("1.20.1"))').replace('Explicit official 1.20.1 demo required','Validated native 1.20.1 installation required')
   t=t.replace('        int seconds = Integer.parseInt(required(p, "deadline.seconds"));','        InstanceSelection.fabric(p);\n        int seconds = Integer.parseInt(required(p, "deadline.seconds"));')
   needle='        PrintStream savedOut = System.out, savedErr = System.err;'
   t=t.replace(needle,'        org.ps4java.auth.LaunchIdentity identity;\n        try(org.ps4java.auth.NativeAccountUi accountUi=new org.ps4java.auth.NativeAccountUi()){try{identity=org.ps4java.auth.AccountSession.authorizeGameProcess(InstanceSelection.accountConfig(),InstanceSelection.demo(),accountUi);}catch(org.ps4java.auth.AccountSession.AuthException failure){accountUi.stage(failure.getMessage());while(!accountUi.pollCancel())Thread.sleep(100);accountUi.returnToLauncher();throw failure;}}\n'+needle)
   needle='            boolean fabric = "fabric".equals(System.getProperty("ps4java.instance.loader","vanilla"));'
   t=t.replace(needle,'            arguments=identity.arguments(arguments);\n            System.setOut(identity.guarded(output));System.setErr(identity.guarded(output));\n            System.out.println("ORBIS_ACCOUNT_MODE "+identity.gameMode()+" ownershipVerified="+identity.ownershipVerified());\n'+needle)
   t=t.replace('event("official_main_invoked_demo_no_credentials",2);','event(identity.ownershipVerified()?"official_main_invoked_verified_ownership":"official_main_invoked_official_demo",2);')
   t=t.replace('            System.setOut(savedOut); System.setErr(savedErr);','            System.setOut(savedOut); System.setErr(savedErr);identity.close();')
  (js/p.name).write_text(t)
 (js/'InstanceSelection.java').write_bytes((HERE/'core/InstanceSelection.java').read_bytes())
 extra=[HERE/'fabric/FabricBoot.java',HERE/'fabric/FabricNames.java',HERE/'fabric/FabricEvents.java',HERE/'services/Json.java',HERE/'services/LauncherServicesWorker.java']+[p for p in (HERE/'auth').glob('*.java')if not p.name.endswith('Reference.java')]
 for p in extra:(js/p.name).write_bytes(p.read_bytes())
 JDK=ROOT/'.deps/jdk-17.0.16+8/bin';image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());classes=out/'classes'
 referenceLibraries=Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries')
 cp=os.pathsep.join([*(str(p)for p in fabric.glob('*.jar')if not p.name.startswith('minecraft-')),*(str(p)for p in referenceLibraries.rglob('*.jar')if '-natives-'not in p.name)])
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-proc:none','-cp',cp,'-XDstringConcat=inline','-d',classes,*js.glob('*.java')],'compile-full-game-fabric-auth-services-bridge')
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-10-23T00:00:00Z','--file',jar,'-C',classes,'.'],'package-bridge');bridge=bind(jar)
 for h in before.glob('*.h'):
  t=transform(h.read_text())
  if h.name=='minecraft_inputs.h':t=t.replace(str(base['observerJar']['bytes'])+'ULL,"'+base['observerJar']['sha256']+'"',str(bridge['bytes'])+'ULL,"'+bridge['sha256']+'"')
  (out/h.name).write_text(t)
 for step in base['commands']:
  c=list(step['command'])
  if '-c'not in c or any('launcher-v185' in x for x in c if x.endswith('.cpp')):continue
  origin=Path(c[c.index('-c')+1]);old=c[c.index('-o')+1];key=next(k for k,v in base['objects'].items()if v['path']==old)
  source=out/origin.name;t=transform(origin.read_text())
  if key=='zero_bootstrap_gpu':
   t='#include "services.h"\n#include "native_ui.h"\n#include "app_dns.h"\n'+t
   libs=':'.join('/app0/runtime/fabric/'+p.name for p in fabric.glob('*.jar')if not p.name.startswith('minecraft-'))
   t=t.replace('-Djava.class.path=/app0/runtime/','-Djava.class.path='+libs+':/app0/runtime/',1)
   # Fresh game processes do not inherit the service JVM's application DNS override.
   original='Ps4NetSetup net; r->code=ps4java_net_acquire(net,stage);ps4java_net_release(net,stage);'
   assert t.count(original)==1;t=t.replace(original,'Ps4NetSetup net; r->code=ps4java_net_acquire(net,stage);if(!r->code){int dns=ps4java_dns_configure("192.168.1.1",nullptr,stage);if(dns&&dns!=EALREADY)r->code=dns;}ps4java_net_release(net,stage);')
   needle='    r->code=ps4java_c1_game_preflight(env,stage);'
   assert t.count(needle)==1;t=t.replace(needle,'    if(orbiscraft_services_mode()){Ps4NetSetup net;r->code=ps4java_net_acquire(net,stage);if(!r->code){int dns=ps4java_dns_configure("192.168.1.1",nullptr,stage);if(dns&&dns!=EALREADY)r->code=dns;}if(!r->code)r->code=orbiscraft_services_loop(env);ps4java_net_release(net,stage);r->destroy_attempted=1;r->destroy_code=vm->DestroyJavaVM();r->destroy_returned=1;ps4java_c1_output_close();return r->code;}\n    r->code=orbiscraft_auth_register(env);if(r->code)return r->code;\n'+needle)
  source.write_text(t);c[c.index('-c')+1]=str(source);dest=out/(key+'.o');c[c.index('-o')+1]=str(dest)
  # Generated headers must precede inherited absolute include directories.
  c[1:1]=['-I',str(out),'-I',str(HERE/'core'),'-I',str(HERE/'auth'),'-I',str(ROOT/'native/dns-policy-v1')]
  run(c,'compile-'+key);sources.append(bind(source));replace[old]=str(dest);objects[key]=bind(dest)
 maincommand=next(x['command']for x in base['commands']if '-c'in x['command']and x['command'][x['command'].index('-o')+1]==base['objects']['main']['path'])
 native=[('store',HERE/'core/store.cpp'),('ui',HERE/'core/ui.cpp'),('platform',HERE/'core/platform.cpp'),('services',HERE/'core/services.cpp'),('catalog_ui',HERE/'core/catalog_ui.cpp'),('account',HERE/'core/account.cpp'),('input_model',HERE/'input/model.cpp'),('orbis_input',HERE/'input/orbis_input.cpp'),('r4_bridge',HERE/'core/r4_bridge.cpp'),('auth_ui',HERE/'auth/native_ui.cpp'),('auth_qr',HERE/'auth/qrcodegen/qrcodegen.c')]
 for key,source in native:
  dest=out/(key+'.o');c=list(maincommand);c[0]=str(LLVM/'clang++.exe');c=[x.replace('-std=gnu11','-std=c++17')for x in c];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest)
  while '-include'in c:
   at=c.index('-include');del c[at:at+2]
  if source.suffix=='.c':c=[x.replace('-std=c++17','-std=c11')for x in c];c[1:1]=['-x','c']
  c[1:1]=['-I',str(out),'-I',str(HERE/'core'),'-I',str(HERE/'input'),'-I',str(HERE/'auth'),'-I',str(ROOT/'native/lwjgl/glfw/devices'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include'),'-I',str(ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include'),'-isystem',str(ROOT/'.deps/openorbis-0.5.4/include/c++/v1')]
  run(c,'compile-launcher-'+key);objects['launcher_'+key]=bind(dest);sources.append(bind(source))
 link=list(next(s['command']for s in base['commands']if '-pie'in s['command']))
 for old,new in replace.items():assert link.count(old)==1;link[link.index(old)]=new
 link=[x for x in link if x not in [base['objects']['launcher_'+k]['path']for k in ['store','ui','platform']]]
 pos=next(i for i,x in enumerate(link)if x.endswith('.a'));link[pos:pos]=[objects['launcher_'+k]['path']for k,_ in native]
 elf=out/'orbiscraft-launcher.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-launcher-link')
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 for row in seed['files']:payloads[row['packagePath']]={k:row[k]for k in ['path','bytes','sha256']}
 sources+=[bind(p)for p in (HERE/'core').glob('*.h')]+[bind(__file__)]
 result=dict(base);result.update(appVersion='1.86',buildId=identity,status='native_Fabric_input_catalog_install_auth_integration_candidate',baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources,commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,javaSources=[bind(p)for p in js.glob('*.java')],minecraftLaunchPayloads=payloads,consoleTested=False,fabricVerified=False,licensedAuthConfigured=False,publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
