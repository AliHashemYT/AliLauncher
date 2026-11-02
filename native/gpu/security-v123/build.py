"""Generate the pinned BSD runtime security configuration and test missing conf."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shutil,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)
def main():
 out=Path('D:/PS4-Java-Builds/gpu-security-1.23')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 jdk=ROOT/'.deps/jdk-17.0.16+8';src=ROOT/'.deps/openjdk17-bsd'
 files=[Path(__file__),HERE/'DigestHomeProbe.java',src/'make/jdk/src/classes/build/tools/makejavasecurity/MakeJavaSecurity.java',src/'src/java.base/share/conf/security/java.security',src/'src/java.base/share/classes/java/security/Security.java']
 inputs={str(p.resolve()):binding(p) for p in files};commands=[]
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(cmd,name,success=True):
  cmd=list(map(str,cmd));p=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,exitCode=p.returncode,log=binding(log)))
  assert (p.returncode==0)==success,(name,str(log));return p.stdout+p.stderr
 classes=out/'classes';classes.mkdir()
 run([jdk/'bin/javac.exe','--release','17','-d',classes,files[1],files[2]],'compile-public-generator-and-probe')
 for p in classes.rglob('*.class'):inputs[str(p.resolve())]=binding(p)
 home=out/'minimal-home';(home/'lib').mkdir(parents=True)
 # Use an actual public host image solely to isolate java.home configuration.
 # No console result or target-JNI execution is simulated by these PC cases.
 shutil.copyfile(jdk/'lib/modules',home/'lib/modules');inputs[str((jdk/'lib/modules').resolve())]=binding(jdk/'lib/modules')
 base=[jdk/'bin/java.exe','-Djava.home='+str(home),'-cp',classes,'DigestHomeProbe']
 missing=run(base,'missing-master-security',False)
 assert 'java.lang.InternalError: Error loading java.security file' in missing
 conf=home/'conf/security';conf.mkdir(parents=True);security=conf/'java.security'
 run([jdk/'bin/java.exe','-cp',classes,'build.tools.makejavasecurity.MakeJavaSecurity',files[3],security,'bsd','amd64','unlimited'],'generate-bsd-security')
 generated=security.read_text();assert 'security.provider.1=SUN' in generated and '.tbd' not in generated and '#ifdef ' not in generated and 'crypto.policy=unlimited' in generated
 present=run(base,'generated-master-security',True);assert 'DIGEST_HOME_PASS SUN' in present
 inputs[str(security.resolve())]=binding(security)
 for p in (jdk/'bin/java.exe',jdk/'bin/javac.exe'):inputs[str(p.resolve())]=binding(p)
 r=dict(schema=1,status='passed_generated_bsd_security_and_missing_config_reference',appVersion='1.23',outputDirectory=str(out),securityFile=binding(security),generatorOs='bsd',generatorArch='amd64',missingConfigReproduced=True,generatedConfigSha256VectorPassed=True,hostJavaImageUsed=True,actualTargetJniExecuted=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()),scope='Actual JDK17 SHA-256 provider initialization fails without java.home/conf/security/java.security and passes the same vector with the pinned public BSD-generated configuration. The 1.22 package omits this required file; its exact console exception was not captured, so it remains a suspected contributor until 1.23 console evidence.')
 for row in inputs.values():assert binding(row['path'])==row
 target=ROOT/'artifacts/gpu-security-reference-1.23.json';target.write_text(json.dumps(r,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=r['status'],report=str(target))))
if __name__=='__main__':main()
