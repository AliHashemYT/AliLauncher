"""Compile event-polling Java fixtures against the pinned source-built modules."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 inputs={};commands=[]
 def bind(p,expected=None):
  p=Path(p).resolve();key=str(p)
  if key not in inputs:inputs[key]=binding(p)
  r=inputs[key]
  if expected:assert r['sha256']==expected['sha256'] and r['bytes']==expected.get('bytes',r['bytes']),str(p)
  return r
 def read(name):
  p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.24.json');stb=read('gpu-stb-java-build-1.23.json');image=read('openjdk-runtime-image.json');unsupported=read('openjdk-unsupported-image.json')
 out=Path('D:/PS4-Java-Builds/gpu-input-java-1.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(cmd,name):
  cmd=list(map(str,cmd));bind(cmd[0]);p=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 bind(__file__)
 modules=[]
 for module,directory,rows in [('java.base',Path(image['directory'])/'classes/java.base',image['classFiles']),('jdk.unsupported',Path(unsupported['sourceClassDirectory']),[r for r in unsupported['inputs'] if r['path'].endswith('.class')])]:
  assert {str(Path(r['path']).resolve()) for r in rows}=={str(p.resolve()) for p in directory.rglob('*.class')}
  for row in rows:bind(row['path'],row)
  modules.append(dict(module=module,classDirectory=str(directory),boundClasses=len(rows),allClassHashesVerified=True))
 cp=[]
 for key in ('coreJar','javaGlfwJar','glJar','javaStbJar','javaStbSessionJar'):
  bind(old[key]['path'],old[key]);cp.append(old[key]['path'])
 annotation=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/com.google.code.findbugs/jsr305/3.0.2/25ea2e8b0c338a877313bd4672d3fe056ea78f0d/jsr305-3.0.2.jar';bind(annotation);cp.append(str(annotation))
 sources=[HERE/'java/Ps4JavaGpuWindowSession.java',HERE/'java/Ps4JavaGpuStbSession.java']
 originals=[ROOT/'native/gpu/java-window-v118/Ps4JavaGpuWindowSession.java',ROOT/'native/gpu/stb-v122/java/org/lwjgl/stb/gpu/Ps4JavaGpuStbSession.java']
 inserted=['            glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling after window creation");\n','                glfwPollEvents();require(glfwGetError(null)==GLFW_NO_ERROR,"input polling before frame");\n']
 for src,prior in zip(sources,originals):
  bind(src);bind(prior);s=src.read_text();assert s.count('glfwPollEvents();')==2
  for line in inserted:assert s.count(line)==1;s=s.replace(line,'')
  assert s==prior.read_text(),'Unrelated Java rendering change'
 classes=out/'classes';classes.mkdir()
 run([jdk/'bin/javac.exe','--system','none','--module-path',os.pathsep.join([str(Path(image['directory'])/'classes'),unsupported['sourceClassDirectory']]),'--add-modules','java.base,jdk.unsupported','-source','17','-target','17','-XDstringConcat=inline','-cp',os.pathsep.join(cp),'-d',classes,*sources],'compile-polling-fixtures')
 jars={};comparisons={};disassembly={}
 for key,prefix,entry in [('javaWindowJar','org/lwjgl/glfw/','org.lwjgl.glfw.Ps4JavaGpuWindowSession'),('javaStbSessionJar','org/lwjgl/stb/gpu/','org.lwjgl.stb.gpu.Ps4JavaGpuStbSession')]:
  with zipfile.ZipFile(old[key]['path']) as z:entries={n:z.read(n) for n in z.namelist()}
  changed=[]
  for p in sorted(classes.rglob('*.class')):
   name=p.relative_to(classes).as_posix()
   if not name.startswith(prefix):continue
   data=p.read_bytes();assert data[:4]==b'\xca\xfe\xba\xbe' and int.from_bytes(data[6:8],'big')==61;bind(p);assert name in entries;entries[name]=data;changed.append(name)
  jar=out/Path(old[key]['path']).name
  with zipfile.ZipFile(jar,'w') as z:
   for name,data in sorted(entries.items()):
    info=zipfile.ZipInfo(name,(2026,10,16,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
  with zipfile.ZipFile(old[key]['path']) as a,zipfile.ZipFile(jar) as b:
   assert set(a.namelist())==set(b.namelist())
   for name in a.namelist():
    if name not in changed:assert a.read(name)==b.read(name),name
  jars[key]=bind(jar);comparisons[key]=dict(changedEntries=changed,otherEntriesUnchanged=True,totalEntries=len(entries))
  code=run([jdk/'bin/javap.exe','-p','-c','-classpath',jar,entry],'javap-'+key)
  render=code.split('private static int render(',1)[1].split('\n  private static ',1)[0]
  poll=[int(x) for x in re.findall(r'^\s*(\d+):\s+invokestatic\s+#[0-9]+\s+// Method org/lwjgl/glfw/GLFW.glfwPollEvents:\(\)V',render,re.M)]
  assert len(poll)==2 and poll[0]<poll[1],str(jar)
  # The second call must lie on a backward edge of the real compiled frame loop.
  backwards=[(int(a),int(b)) for a,b in re.findall(r'^\s*(\d+):\s+goto\s+(\d+)',render,re.M) if int(b)<int(a)]
  assert any(target<=poll[1]<jump for jump,target in backwards),'Poll is outside compiled frame loop'
  assert render.index('GLFW.glfwCreateWindow:')<render.index('GLFW.glfwPollEvents:')<render.index('GLFW.glfwMakeContextCurrent:')
  disassembly[key]=dict(pollCallOffsets=poll,frameLoopBackwardEdges=backwards,pollAfterWindowCreation=True,pollInsideCompiledFrameLoop=True)
 assert comparisons['javaStbSessionJar']['changedEntries']==['org/lwjgl/stb/gpu/Ps4JavaGpuStbSession.class']
 result=dict(schema=1,status='compiled_and_inspected_actual_java_gpu_input_polling',outputDirectory=str(out),jars=jars,comparisons=comparisons,compiledPolling=disassembly,sourceBuiltCompilationModules=modules,dataWorkerAndResourcesUnchanged=True,inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,scope='Only add event polling/error checks after creation and inside both existing Java rendering loops. Compiled Java17 bytecode and source deltas checked. STB data worker/resources and native adapters unchanged. No supplied GPU or full synthetic console success.')
 target=ROOT/'artifacts/gpu-input-java-build-1.25.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
 derived={**stb,'outputDirectory':str(out),'workerJar':jars['javaStbSessionJar'],'jar':jars['javaStbSessionJar'],'inputs':list(inputs.values()),'pollingBuild':binding(target),'sourceBuiltCompilationModules':modules,'scope':'New GPU session adds polling; the separately PC-tested STB data worker and resources are byte-identical. No new PC GPU execution claim.'}
 p=ROOT/'artifacts/gpu-stb-java-build-1.25.json';assert not p.exists();p.write_text(json.dumps(derived,indent=2)+'\n');print(json.dumps(dict(status=result['status'],jars=jars)))
if __name__=='__main__':main()
