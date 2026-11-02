"""Pinned OpenJDK ProcessBuilder: report unavailable Orbis child processes as checked IO.
The signed Minecraft JAR, runtime image, ProcessImpl and all desktop paths stay unchanged.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';SRC=ROOT/'.deps/openjdk17-bsd';PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/process-compat-1.78-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/process-compat-1.78')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,label):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 original=SRC/'src/java.base/share/classes/java/lang/ProcessBuilder.java';raw=original.read_bytes().replace(b'\r\n',b'\n')
 blob=run(['git','-c','safe.directory='+str(SRC),'-C',SRC,'rev-parse',PIN+':src/java.base/share/classes/java/lang/ProcessBuilder.java'],'pinned-source-blob').strip()
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob
 anchor='        try {\n            Process process = ProcessImpl.start(cmdarray,'
 content=raw.decode('utf-8');assert content.count(anchor)==1
 content=content.replace(anchor,'''        try {
            // Orbis has no supported child-process/desktop viewer service.
            // Fail before ProcessImpl initializes (which otherwise throws Error).
            // Runtime.exec and startPipeline share this checked failure boundary.
            if ("Orbis".equals(System.getProperty("os.name"))) {
                throw new IOException("Orbis external applications are unavailable; the saved file remains at its original path");
            }
            Process process = ProcessImpl.start(cmdarray,''')
 selected=out/'source/java/lang/ProcessBuilder.java';selected.parent.mkdir(parents=True);selected.write_text(content,encoding='utf-8')
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'));classes=out/'classes'
 run([JDK/'bin/javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--patch-module','java.base='+str(out/'source'),'-implicit:none','-XDstringConcat=inline','-d',classes,selected],'compile-target-ProcessBuilder')
 jar=out/'ps4-process-compat.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-bootstrap-patch')
 # All nested classes are compiled from the same pinned file; no host classes copied.
 legal=out/'legal';legal.mkdir()
 for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):shutil.copyfile(SRC/name,legal/name)
 run([JDK/'bin/javac.exe','-d',out,HERE/'ProcessCompatReference.java'],'compile-process-reference')
 for setting in ('Orbis','Windows 11'):
  output=run([JDK/'bin/java.exe','--patch-module=java.base='+str(jar),'-Dos.name='+setting,'-cp',out,'ProcessCompatReference',setting],'checked-Orbis'if setting=='Orbis'else'desktop-preserved')
  assert 'PROCESS_COMPAT_PASS'in output
 report=dict(schema=1,status='source_derived_Orbis_checked_process_failure_PC_verified',outputDirectory=str(out),sourceCommit=PIN,original=bind(original),source=bind(selected),jar=bind(jar),commands=commands,tests=bind(HERE/'ProcessCompatReference.java'),builder=bind(__file__),signedMinecraftJarChanged=False,runtimeImageChanged=False,externalProcessSuccessFaked=False,consoleTested=False)
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(str(target),flush=True)
if __name__=='__main__':main()
