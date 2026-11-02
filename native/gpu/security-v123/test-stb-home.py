"""Run the unchanged actual STB data worker with/without the generated conf."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shutil,subprocess
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=d)
def main():
 out=Path('D:/PS4-Java-Builds/gpu-stb-home-reference-1.23')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 jdk=ROOT/'.deps/jdk-17.0.16+8';p=ROOT/'artifacts/gpu-stb-java-build-1.22.json';java=json.loads(p.read_text());s=ROOT/'artifacts/gpu-security-reference-1.23.json';sec=json.loads(s.read_text());fixture=Path(java['outputDirectory']);home=out/'home';(home/'lib').mkdir(parents=True);(home/'bin').mkdir();(home/'conf/security').mkdir(parents=True)
 inputs=[binding(Path(__file__)),binding(p),binding(s),binding(jdk/'bin/java.exe')]
 for src,dest in [(jdk/'lib/modules',home/'lib/modules'),(Path(sec['securityFile']['path']),home/'conf/security/java.security'),*[(x,home/'bin'/x.name) for x in (jdk/'bin').glob('*.dll')]]:
  inputs.append(binding(src));shutil.copyfile(src,dest);assert binding(src)['sha256']==binding(dest)['sha256']
 for key in ('coreJar','stbJar','jar'):assert binding(java[key]['path'])==java[key];inputs.append(java[key])
 cp=os.pathsep.join([str(fixture/'reference-classes'),*[java[k]['path'] for k in ('coreJar','glfwJar','glJar','stbJar','jar')]])
 cmd=list(map(str,[jdk/'bin/java.exe','-Xcheck:jni','-Xmx128m','-Djava.home='+str(home),'-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Djava.library.path='+str(fixture),'-cp',cp,'org.lwjgl.stb.gpu.StbGpuReference',java['coreJar']['path'],java['stbJar']['path'],java['jar']['path'],out,'success']))
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 logs=[]
 def run(name):
  result=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(name+'.log');log.write_text(result.stdout+result.stderr);logs.append(binding(log));return result
 with_conf=run('actual-stb-generated-security');assert with_conf.returncode==0,str(logs[-1])
 assert 'STB_GPU_REFERENCE_PASS success' in with_conf.stdout and len(re.findall('STB_GPU_DATA_PASS checks=295',with_conf.stdout))==2
 config=home/'conf/security/java.security';disabled=home/'conf/security/java.security.disabled';config.rename(disabled)
 try:
  missing=run('actual-stb-missing-security');assert missing.returncode!=0 and 'java.lang.InternalError: Error loading java.security file' in missing.stderr,str(logs[-1])
 finally:disabled.rename(config)
 report=dict(schema=1,status='passed_actual_stb_minimal_home_configuration_reference',appVersion='1.23',unchangedJavaBuild=binding(p),unchangedWorkerJar=java['jar'],securityReference=binding(s),securityFile=sec['securityFile'],withConfigurationPassed=True,withoutConfigurationReproducedInternalError=True,actualStbJniExecuted=True,actualJavaExecuted=True,successWorkers=2,checksPerWorker=295,actualGpuExecuted=False,consoleTested=False,nativePlay=False,inputs=inputs,logs=logs,command=cmd,scope='Unchanged1.22 actual STB data worker succeeds twice with pinned BSD-generated security configuration in an isolated PC java.home and fails with the exact missing-master-security InternalError when that one file is withheld. Host JDK/native DLLs are used only for the explicit PC reference. No console exception or GPU result inferred.')
 target=ROOT/'artifacts/gpu-stb-home-reference-1.23.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
