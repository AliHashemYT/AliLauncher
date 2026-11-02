"""Run the new socket and empty-trust cases with exact target JSSE class bytes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-source-jsse-reference-v4.json';assert not target.exists()
 imagep=ROOT/'artifacts/java-minecraft-text-image-v2.json';image=json.loads(imagep.read_text());base=image['moduleArchives']['java.base'];assert binding(base['path'])==base
 out=Path('D:/PS4-Java-Builds/minecraft-source-jsse-reference-v4')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);patch=out/'target-jsse';files=[]
 with zipfile.ZipFile(base['path']) as z:
  for name in z.namelist():
   if name.startswith(('classes/sun/security/ssl/','classes/sun/security/util/','classes/sun/security/validator/','classes/sun/security/provider/certpath/','classes/javax/net/ssl/')) and name.endswith('.class'):
    rel=Path(name).relative_to('classes');assert '..' not in rel.parts;p=patch/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name));files.append(binding(p))
 assert len(files)>300
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 commands=[];inputs=[binding(__file__),binding(imagep),base];results=[]
 for label,report,needle in [('five-sockets','minecraft-socket-java-reference-v2.json','SOCKET_JAVA_PASS mask=31 checks=35'),('empty-trust','minecraft-empty-trust-cleanup-reference-v1.json','EMPTY_TRUST_REJECTED_WITH_SSL_EXCEPTION_AND_PEER_CLOSED')]:
  rp=ROOT/'artifacts'/report;inputs.append(binding(rp));r=json.loads(rp.read_text());c=list(r['commands'][-1]['command']);clog=out/(label+'-classes.log');c[1:1]=['--patch-module','java.base='+str(patch),'-Xlog:class+load=info:file='+str(clog).replace('\\','/')]
  result=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(label+'.log');log.write_text(result.stdout+result.stderr);commands.append(dict(command=c,exitCode=result.returncode,log=binding(log)));assert result.returncode==0 and needle in result.stdout,str(log)
  source_lines=[l for l in clog.read_text().splitlines() if 'sun.security.ssl.SSLSocketImpl source:' in l];assert len(source_lines)==1 and '/target-jsse' in source_lines[0].replace('\\','/')
  results.append(dict(scenario=label,actualTargetJsseBytecodeLoaded=True,loadProof=source_lines,classLog=binding(clog)))
 value=dict(schema=1,status='exact_target_jsse_socket_and_empty_trust_reference_passed',targetJavaBaseJmod=base,inputs=inputs,classFiles=files,classCount=len(files),commands=commands,results=results,certificateValidationEnabled=True,productionTrustChanged=False,hostNativeSocketLayerUsed=True,consoleTested=False,nativePlay=False,scope='Exact source-built target sun.security.ssl class bytes patched onto host Java17, plus exact source EC provider. Five actual loopback socket scenarios35checks and empty-trust cleanup repeat. Host kernel/nativeNet remains host, so target JNI/Orbis behavior remains for158.')
 target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(report=str(target),classes=len(files))))
if __name__=='__main__':main()
