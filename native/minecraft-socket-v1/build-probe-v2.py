"""Compile against the source jmods and execute real host SSLSocket scenarios."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-socket-java-reference-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-socket-java-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  v=binding(p);assert row is None or row==v
  assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);bind(HERE/'v2/SocketStreamProbe.java');image=read('java-ec-image-v1.json');ec=read('java-ec-source-v1.json');tls=read('java-tls-loopback-reference-v1.json');bind(tls['probeJar']['path'],tls['probeJar'])
 jmods=Path(image['outputDirectory'])/'final-jmods';provider=Path(ec['outputDirectory'])/'classes'
 for row in image['moduleArchives'].values():bind(row['path'],row)
 for row in ec['classFiles']:bind(row['path'],row)
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);return r.stdout
 classes=out/'classes';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base,jdk.crypto.ec','-source','17','-target','17','-XDstringConcat=inline','-d',classes,HERE/'v2/SocketStreamProbe.java'],'compile-source-target-probe')
 with zipfile.ZipFile(tls['probeJar']['path']) as z:
  for name in z.namelist():
   if name.startswith('tls-test/') and not name.endswith('/'):
    p=classes/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name));bind(p)
 jar=out/'ps4-socket-stream-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-target-probe');bind(jar)
 driver=out/'SocketHostReference.java';driver.write_text('public class SocketHostReference {public static void main(String[] a)throws Exception {int mask=SocketStreamProbe.hostReference();if(mask!=31||SocketStreamProbe.checks()!=35)throw new AssertionError("socket "+mask+"/"+SocketStreamProbe.checks());System.out.println("SOCKET_JAVA_PASS mask="+mask+" checks="+SocketStreamProbe.checks());}}');bind(driver)
 run([JDK/'bin/javac.exe','-cp',jar,'-d',out/'driver',driver],'compile-host-driver')
 text=run([JDK/'bin/java.exe','-Xint','-Xms8m','-Xmx128m','-Djava.net.preferIPv4Stack=true','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','--patch-module','jdk.crypto.ec='+str(provider),'-cp',str(out/'driver')+os.pathsep+str(jar),'SocketHostReference'],'execute-real-stream-and-ssl-sockets');assert 'SOCKET_JAVA_PASS mask=31 checks=35' in text
 result=dict(schema=1,status='passed_real_host_socket_availability_and_sslsocket_failure_cleanup',outputDirectory=str(out),probeJar=bind(jar),source=bind(HERE/'v2/SocketStreamProbe.java'),expectedMask=31,expectedChecks=35,scenarios=['raw_socket_partial_read_available_eof_and_closed_rejection','tls13_encrypted_exchange_and_close','wrong_hostname_rejected_and_closed','unrelated_root_rejected_and_closed','expired_leaf_rejected_and_closed'],defaultCertificateValidationPreserved=True,publicFixtureOnly=True,productionTrustUnchanged=True,actualHostSocketsExecuted=True,hostNetworkingUsed=True,targetNativesExecuted=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target))
if __name__=='__main__':main()
