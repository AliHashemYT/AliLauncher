from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,zipfile
target=ROOT/'artifacts/launcher-controlify-reference-2.13-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/controlify-reference-2.13')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
seed=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text())
mod=next(m for m in seed['mods'] if m['modId']=='controlify');jar=Path(seed['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8/mods/Controlify-1.6.0+1.20.jar'
assert bind(jar)['sha256']=='dc15458c8b628ae500533cab988122512ab58c0206ee49e253db837dbfa35eb7'
with zipfile.ZipFile(jar)as z:meta=json.loads(z.read('fabric.mod.json'));assert meta['id']=='controlify' and meta['version']=='1.6.0+1.20'
pool=json.loads((ROOT/'artifacts/fabric-resource-pool-1.94-v1.json').read_text());fabric=Path(pool['packageRoot'])/'runtime/fabric'
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';cp=os.pathsep.join(str(p)for p in fabric.glob('*.jar'));classes=out/'classes';commands=[];env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
sources=[HERE/'fabric/ControlifyProfilePolicy.java',HERE/'fabric/ControlifyPolicyReference.java',HERE/'services/Json.java']
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',classes,*sources],'compile-config-policy')
s=run([jdk/'java.exe','-Xverify:all','-cp',str(classes)+os.pathsep+cp,'org.ps4java.fabric.ControlifyPolicyReference',out/'state'],'migration-backup-preservation-interruption-rejection');assert 'CONTROLIFY_POLICY_PASS'in s
upstream=run([jdk/'javap.exe','-p','-c','-cp',jar,'dev.isxander.controlify.Controlify'],'inspect-authentic-Controlify-discovery-branch')
assert all(x in upstream for x in ['GlobalSettings.delegateSetup:Z','discoverControllers','GLFW.glfwJoystickPresent','GlobalSettings.vibrationOnboarded:Z','GlobalSettings.loadVibrationNatives:Z'])
boot=(HERE/'fabric/FabricBoot.java').read_text();assert boot.index('knot.init(gameArgs)')<boot.index('ControlifyProfilePolicy.initialize()')<boot.index('return target;')
source=(HERE/'fabric/ControlifyProfilePolicy.java').read_text();assert 'getOrigin().getPaths()'in source and 'SHA='in source
target.write_text(json.dumps(dict(schema=1,status='PC_Controlify_config_transaction_and_actual_upstream_discovery_branch_pass',outputDirectory=str(out),commands=commands,source=[bind(p)for p in sources],upstreamJar=bind(jar),upstreamJarUnmodified=True,customControllerMod=False,configurationAfterYosbrPreLaunchBeforeClientInit=True,symlinkTestExecuted='symlinkChecksExecuted=1'in s,physicalPs4InputVerified=False),indent=2)+'\n');print(target)
