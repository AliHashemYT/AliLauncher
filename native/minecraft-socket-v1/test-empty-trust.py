"""Host reproduction of the real157 TLS precursor, without changing policy."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-empty-trust-cleanup-reference-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-socket-java-reference-v2.json';b=json.loads(bp.read_text());assert binding(b['probeJar']['path'])==b['probeJar']
 ec=json.loads((ROOT/'artifacts/java-ec-source-v1.json').read_text());provider=Path(ec['outputDirectory'])/'classes'
 out=Path('D:/PS4-Java-Builds/minecraft-empty-trust-cleanup-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60);p=out/(n+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(p)));assert r.returncode==0,str(p);return r.stdout
 run([JDK/'bin/javac.exe','-cp',b['probeJar']['path'],'-d',out/'classes',HERE/'EmptyTrustCleanup.java'],'compile')
 text=run([JDK/'bin/java.exe','-Xint','-Xmx128m','-Djava.net.preferIPv4Stack=true','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','--patch-module','jdk.crypto.ec='+str(provider),'-cp',str(out/'classes')+os.pathsep+b['probeJar']['path'],'EmptyTrustCleanup'],'execute')
 assert 'EMPTY_TRUST_REJECTED_WITH_SSL_EXCEPTION_AND_PEER_CLOSED' in text
 result=dict(schema=1,status='empty_trust_fails_closed_as_catchable_ssl_exception_on_host',source=binding(HERE/'EmptyTrustCleanup.java'),test=binding(__file__),probeBuild=binding(bp),commands=commands,inputs=[binding(bp),b['probeJar']],certificateValidationEnabled=True,noTrustAnchorAdded=True,productionPolicyChanged=False,actualTargetNativeExecuted=False,consoleTested=False,nativePlay=False,scope='Real empty-trust precursor followed through unmodified host SSLSocket closure. No truststore bypass or live request. Supports testing the missing native repair before changing production trust; does not establish this outcome on PS4.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
