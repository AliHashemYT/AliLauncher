from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,os,shutil
from common import ROOT,HERE,bind
out=Path('H:/PS4-Java-Builds/launcher-integration-1.87')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
revision=__import__('sys').argv[1]if len(__import__('sys').argv)>1 else 'v1'
build=json.loads((ROOT/('artifacts/native-launcher-build-1.87-'+revision+'.json')).read_text());b=Path(build['outputDirectory']);jdk=ROOT/'.deps/jdk-17.0.16+8/bin';seed=json.loads((ROOT/'artifacts/native-fabric-seed-1.87-v3.json').read_text());fabric=Path(seed['packageRoot'])/'runtime/fabric'
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
steps=[]
def run(c,label,timeout=180):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);steps.append(dict(command=c,exitCode=r.returncode,log=bind(p)));print(label,r.returncode,flush=True);assert r.returncode==0,p.read_text()[-2800:];return r.stdout
classes=out/'reference-classes';cp=os.pathsep.join([str(b/'classes'),*(str(p)for p in fabric.glob('*.jar'))])
refs=[HERE/'auth/AuthReference.java',HERE/'services/NetworkReference.java',HERE/'services/OfficialInstallReference.java',HERE/'services/ServicesReference.java',HERE/'fabric/BootReference.java',HERE/'fabric/CombinedReference.java',HERE/'fabric/SafeModeReference.java']
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',classes,*refs],'compile-reference-over-actual-game-service-bridge')
cp=os.pathsep.join([str(classes),cp]);trust=ROOT/'artifacts/launcher-trust-1.87-v1.json';trust=json.loads(trust.read_text())['store']['path']
run([jdk/'java.exe','-Xverify:all','-Dps4java.trustStore='+trust,'-cp',cp,'org.ps4java.auth.AuthReference',out/'auth-state'],'auth-protocol-vault-refresh-secret-redaction')
run([jdk/'java.exe','-Xverify:all','-Xmx256m','-cp',cp,'org.ps4java.services.ServicesReference',out/'services-state'],'real-service-safe-installs-packs-rollback-fixtures')
run([jdk/'java.exe','-Xverify:all','-Dps4java.trustStore='+trust,'-cp',cp,'org.ps4java.services.NetworkReference',out/'network.json'],'actual-packaged-trust-public-HTTPS-endpoints',240)
run([jdk/'java.exe','-Xmx512m','-Xverify:all','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-Dps4java.trustStore='+trust,'-cp',cp,'org.ps4java.services.OfficialInstallReference',out/'official-install-state',ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar','H:/PS4-Java-Builds/launcher-official-fixtures-1.87/assets','D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries'],'official-client-libraries-assets-install-corruption-repair-reference',1200)
(out/'receipt.json').write_text(json.dumps(dict(schema=1,build=build['executable'],status='PC_reference_pass',commands=steps,consoleTested=False),indent=2)+'\n');print(out/'receipt.json')
