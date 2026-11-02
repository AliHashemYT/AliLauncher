"""Actual desktop GPU/provider ownership and exceptional-return tests."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-gl-provider-lifecycle-v1.json';assert not target.exists()
 report=ROOT/'artifacts/minecraft-real-launch-reference-v5.json';host=json.loads(report.read_text());assert binding(host['source']['path'])==host['source']
 command=host['commands'][-1]['command'];cfg=Path(host['hostConfiguration']['path']).read_text();libs=[line.split('=',1)[1] for line in cfg.splitlines() if line.startswith('library.') and not line.startswith('library.count=')]
 cp=os.pathsep.join([host['bridgeJar']['path'],*libs]);out=Path('D:/PS4-Java-Builds/minecraft-gl-provider-lifecycle-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ)
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 commands=[]
 def run(c,name):
  c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,env=env,timeout=90);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(log)));assert r.returncode==0,str(log);return r.stdout
 run([jdk/'bin/javac.exe','-cp',cp,'-d',out,HERE/'ProviderLifecycle.java'],'compile')
 native=[x for x in command if x.startswith('-Djava.library.path=') or x.startswith('-Dorg.lwjgl.librarypath=')]
 text=run([jdk/'bin/java.exe','-Xcheck:jni','-Dorg.lwjgl.opengl.explicitInit=true',*native,'-cp',str(out)+os.pathsep+cp,'ProviderLifecycle'],'execute')
 assert 'PROVIDER_LIFECYCLE_CHECKS=20' in text
 result=dict(schema=1,status='actual_glfw_provider_lifecycle_and_exception_paths_passed_on_host',checks=20,reference=binding(report),source=binding(HERE/'ProviderLifecycle.java'),productionSource=host['source'],bridge=host['bridgeJar'],builder=binding(__file__),commands=commands,actualGlfwAndOpenGl=True,injectedAddresses=False,bodyExceptionInjected=True,existingProviderPreserved=True,replacedProviderPreserved=True,ownedProviderReleased=True,consoleTested=False,nativeTitleVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
