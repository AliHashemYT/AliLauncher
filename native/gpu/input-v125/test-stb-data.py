"""Run real STB JNI/data checks with the new polling JAR, without a GPU claim."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,subprocess
import importlib.util
HERE=Path(__file__).parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('polling_build',HERE/'build-java.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def main():
 oldpath=ROOT/'artifacts/gpu-stb-java-build-1.22.json';old=json.loads(oldpath.read_text());newpath=ROOT/'artifacts/gpu-input-java-build-1.25.json';new=json.loads(newpath.read_text());jar=new['jars']['javaStbSessionJar'];assert b.binding(jar['path'])==jar
 fixture=Path(old['outputDirectory']);out=Path('D:/PS4-Java-Builds/gpu-stb-polling-data-1.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
 env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env.get('PATH','')
 java=ROOT/'.deps/jdk-17.0.16+8/bin/java.exe';cp=os.pathsep.join([str(fixture/'reference-classes'),*[old[k]['path'] for k in ('coreJar','glfwJar','glJar','stbJar')],jar['path']]);commands=[];workers=[];cases=[]
 for mode in ('success','corrupt-font','wrong-origin','missing-native'):
  library=fixture/'missing-native' if mode=='missing-native' else fixture
  cmd=[str(java),'-Xcheck:jni','-Xmx128m','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Djava.library.path='+str(library)]
  if mode=='corrupt-font':cmd+=['-Dps4java.gpu.stb.corruptFont=true']
  cmd+=['-cp',cp,'org.lwjgl.stb.gpu.StbGpuReference',old['coreJar']['path'],old['stbJar']['path'],str(out/'wrong.jar') if mode=='wrong-origin' else jar['path'],str(out),mode]
  r=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(mode+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=b.binding(log)));assert not r.returncode and 'STB_GPU_REFERENCE_PASS '+mode in r.stdout and 'WARNING in native method' not in r.stdout+r.stderr,str(log)
  if mode=='success':
   matches=re.findall(r'STB_GPU_DATA_PASS checks=(\d+) atlasNonzero=(\d+) atlasPartial=(\d+) atlasSha=([0-9a-f]{64}) canvasSha=([0-9a-f]{64})',r.stdout);assert len(matches)==2 and matches[0]==matches[1]
   workers=[dict(checks=int(c),atlasNonzero=int(n),atlasPartial=int(p),atlasSha256=a,canvasSha256=s) for c,n,p,a,s in matches];assert all(w['checks']==295 for w in workers)
  cases.append(dict(mode=mode,passed=True))
 inputs=[b.binding(p) for p in [__file__,HERE/'build-java.py',oldpath,newpath,java,Path(jar['path']),fixture/'lwjgl.dll',fixture/'lwjgl_stb.dll',*list((fixture/'reference-classes').rglob('*.class'))]]
 for key in ('coreJar','glfwJar','glJar','stbJar'):assert b.binding(old[key]['path'])==old[key];inputs.append(old[key])
 report=dict(schema=1,status='passed_actual_stb_data_with_polling_fixture',workerJar=jar,pollingBuild=b.binding(newpath),workers=workers,cases=cases,casesPassed=4,inputs=inputs,commands=commands,actualJavaExecuted=True,actualStbJniExecuted=True,actualGpuExecuted=False,consoleTested=False,nativePlay=False,scope='Actual unchanged STB data worker/resources from the new polling JAR: two deterministic workers and missing-native/corrupt-font/origin rejection checks. Polling/GPU methods are not executed on this PC.')
 target=ROOT/'artifacts/gpu-stb-polling-data-reference-1.25.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],cases=4,workers=2)))
if __name__=='__main__':main()
