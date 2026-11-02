"""Compile against the target module sources; execute real host file operations."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-durability-java-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-durability-java-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 ip=ROOT/'artifacts/java-minecraft-text-image-v2.json';image=json.loads(ip.read_text());jmods=Path(image['outputDirectory'])/'jmods';inputs={};commands=[]
 def bind(p,row=None):
  v=binding(p);assert row is None or row==v;assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 bind(__file__);bind(HERE/'DurabilityProbe.java');bind(ip)
 for row in image['moduleArchives'].values():bind(row['path'],row)
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);return r.stdout
 classes=out/'classes';run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base','-source','17','-target','17','-XDstringConcat=inline','-d',classes,HERE/'DurabilityProbe.java'],'compile-against-target')
 jar=out/'ps4-durability-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-probe');bind(jar)
 driver=out/'DurabilityHostReference.java';driver.write_text('public class DurabilityHostReference {public static void main(String[] a)throws Exception {int mask=DurabilityProbe.run(a[0]);System.out.println("DURABILITY_JAVA_PASS mask="+mask+" checks="+DurabilityProbe.checks());if(mask!=31)throw new AssertionError("mask");boolean refused=false;try{DurabilityProbe.run(a[0]);}catch(IllegalStateException expected){refused=true;}if(!refused)throw new AssertionError("reentry");}}');bind(driver)
 run([JDK/'bin/javac.exe','-cp',jar,'-d',out/'driver',driver],'compile-host-driver');root=out/'files';root.mkdir()
 text=run([JDK/'bin/java.exe','-Xint','-Xms8m','-Xmx128m','-Xcheck:jni','--limit-modules','java.base','-cp',str(out/'driver')+os.pathsep+str(jar),'DurabilityHostReference',root],'execute-real-host-durability')
 import re
 match=re.search(r'DURABILITY_JAVA_PASS mask=31 checks=(\d+)',text);assert match;checks=int(match[1]);assert checks>=35 and not list(root.iterdir())
 result=dict(schema=1,status='real_host_file_force_lock_truncate_and_cleanup_passed',outputDirectory=str(out),probeJar=bind(jar),source=bind(HERE/'DurabilityProbe.java'),builder=bind(__file__),targetImage=bind(ip),expectedMask=31,expectedChecks=checks,scenarios=['force_false_true_and_reopened_bytes','truncate_position_append_and_readback','exclusive_lock_overlap_release_reacquire_and_close','read_only_mutation_rejection_shared_lock_and_force','closed_channel_rejection_exception_scope_and_cleanup'],actualHostFileOperations=True,targetNativesExecuted=False,powerLossPersistenceEstablished=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target));print('checks='+str(checks))
if __name__=='__main__':main()
