"""Reproduce the physical world-entry failure with the actual Orbis module-loader map."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,shutil
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
out=Path('G:/OrbisCraft-Builds/forge-naming-reference-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
modulePath=ROOT/'artifacts/launcher-modulepath-1.95-v1.json';m=load(modulePath)
patch=out/'module-map/jdk/internal/module/ModuleLoaderMap$Modules.class';patch.parent.mkdir(parents=True);shutil.copyfile(m['loaderPolicyClass']['path'],patch)
b=load(ROOT/'artifacts/native-launcher-build-2.23-v2.json');content=Path('G:/OrbisCraft-Builds/legacy189/run-20261025T063320116103Z/content');plan=load(content/'shared/1.8.9/forge-11.15.1.2318/launch-plan.json')
seed=load(ROOT/'artifacts/launcher-mod-compat-2.02-v1.json');asm=list((Path(seed['packageRoot'])/'runtime/fabric').glob('asm*.jar'))
source=ROOT/'native/legacy-runtime-v227/reference/ForgeNamingReference.java';jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];env=os.environ.copy()
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=40);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);return r.stdout
cp=os.pathsep.join(map(str,[out/'classes',Path(b['outputDirectory'])/'classes',*asm]));run([jdk/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',out/'classes',source],'compile')
for mode,policyPath in [('old',ROOT/'artifacts/launcher-legacy-payloads-2.23-v2.json'),('fixed',ROOT/'artifacts/launcher-legacy-payloads-2.27-v8.json')]:
 p=load(policyPath);tweak=p['payloads']['runtime/legacy189/forge-native-tweaker.jar']['path'];urls=[tweak,*[content/n for n in plan['classpath']]]
 text=run([jdk/'java.exe','--limit-modules','java.base,java.logging,java.management,java.xml,jdk.unsupported,java.naming,jdk.naming.dns','--patch-module','java.base='+str(out/'module-map'),'-Xverify:all','-cp',cp,'org.ps4java.legacy.reference.ForgeNamingReference',mode,*urls],mode)
 assert ('FORGE_NAMING_OLD_FAILURE_REPRODUCED' if mode=='old' else 'FORGE_NAMING_PASS')in text
target=ROOT/'artifacts/launcher-forge-naming-reference-2.27-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,source=bind(source),modulePolicy=bind(modulePath),commands=commands,oldFailureReproduced=True,realMojangNettyInitialized=True,mojangBlockerInstalled=True,JndiFromPlatformClassLoader=True,vecmathStillIsolated=True,physicalPS4Verified=False,outputDirectory=str(out)),indent=2)+'\n',encoding='utf8');print(target)
