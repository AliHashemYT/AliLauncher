from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/minecraft-world-storage-java-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-storage-java-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());env=dict(os.environ)
for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
commands=[]
for c,n in [([JDK/'bin/javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','-d',out/'classes',HERE/'storage-v2/WorldStorageProbe.java'],'compile-target-api'),([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',out/'ps4-world-storage-probe.jar','-C',out/'classes','.'],'package'),([JDK/'bin/java.exe','-cp',out/'classes','WorldStorageProbe',out],'execute-real-file-reference')]:
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=90);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
m=re.search(r'WORLD_STORAGE_CHECKS (\d+)',r.stdout);assert m;count=int(m[1]);assert count>=55 and not list(out.glob('ps4-world-io-*'))
target.write_text(json.dumps(dict(schema=1,status='real_file_positioned_scatter_sector_compression_atomic_save_reference_passed',outputDirectory=str(out),source=bind(HERE/'storage-v2/WorldStorageProbe.java'),builder=bind(__file__),probeJar=bind(out/'ps4-world-storage-probe.jar'),expectedChecks=count,targetModulesUsedForCompilation=True,hostReferencePassed=True,temporaryFilesCleaned=True,consoleTested=False,commands=commands),indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=count)))
