from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,os
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
p=ROOT/'artifacts/fabric-resource-pool-1.94-v1.json';b=json.loads(p.read_text());target=ROOT/'artifacts/fabric-resource-pool-reference-2.24-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/fabric-resource-reference-2.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
commands=[];jdk=ROOT/'.deps/jdk-17.0.16+8/bin';patch=Path(b['outputDirectory'])/'zipfs-classes';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
args=['--add-modules','jdk.zipfs','--patch-module','jdk.zipfs='+str(patch),'--add-exports','jdk.zipfs/jdk.nio.zipfs=ALL-UNNAMED']
run([jdk/'javac.exe',*args,'-d',out/'classes',HERE/'ZipfsPoolReference.java'],'compile-real-ZipFS-pool-reference')
for mode in ['stock','pool']:run([jdk/'java.exe',*args,'--add-opens','jdk.zipfs/jdk.nio.zipfs=ALL-UNNAMED','-Xverify:all','-cp',out/'classes','org.ps4java.fabric.ZipfsPoolReference',out/mode,mode],'actual-'+mode+'-96-filesystems-content-concurrency-close-mutation')
target.write_text(json.dumps(dict(schema=1,status='actual_JDK_ZipFS_pool_reference_PC_pass',poolBuild=bind(p),source=bind(HERE/'ZipfsPoolReference.java'),outputDirectory=str(out),commands=commands,stockRetainedChannels=96,pooledMaximumRetainedChannels=8,concurrentReaders=6,writableModePreserved=True,readOnlyMutationDetected=True,physicalPs4Verified=False,ps4EffectiveDescriptorLimitMeasured=False,notes='WSL is unavailable; no Unix ulimit experiment performed. Actual Windows Java ZIP channels, resources and concurrency exercised; does not establish PS4 gameplay.'),indent=2)+'\n');print(target)
