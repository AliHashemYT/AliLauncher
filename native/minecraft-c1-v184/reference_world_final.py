import pathlib,json,zipfile,os,subprocess,shutil,datetime,hashlib
root=pathlib.Path.cwd();here=root/'native/minecraft-c1-v184';b=json.load(open('artifacts/minecraft-c1-build-1.84-v5.json'));r=json.load(open('artifacts/game-performance-reference-1.81-v1.json'));out=pathlib.Path('D:/PS4-Java-Builds/game-performance-exact-1.84')/datetime.datetime.now(datetime.timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
def bind(p):
 p=pathlib.Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
classes=out/'classes';shutil.copytree(pathlib.Path(r['outputDirectory'])/'classes',classes,copy_function=shutil.copyfile)
prefixes=['org/ps4java/launch/'+x for x in ['ChunkTimings','ChunkProfileLoader','GameplayPatches','TransitionHooks','MeshLightCache','MeshPatches','ChunkPipeline','ChunkTraceBuffer','PipelinePatches']];replaced=[]
with zipfile.ZipFile(b['observerJar']['path'])as z:
 for name in z.namelist():
  if name.endswith('.class')and any(name==p+'.class'or name.startswith(p+'$')for p in prefixes):
   dest=classes/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name));replaced.append(name)
env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label,timeout=180,cwd=None):
 c=list(map(str,c));p=subprocess.run(c,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True);return p.stdout+p.stderr
jar=out/'exact-target-agent.jar';run([root/'.deps/jdk-17.0.16+8/bin/jar.exe','--create','--file',jar,'--manifest',pathlib.Path(r['outputDirectory'])/'MANIFEST.MF','-C',classes,'.'],'package-exact-target-classes')
c=list(next(x['command']for x in r['commands']if 'org.ps4java.launch.CacheLoaderReference'in x['command']));i=c.index('-cp');c[i+1]=str(jar);s=run(c,'exact-sparse-target-classes-real-codec-verifier-policy',300);assert'CACHE_REFERENCE_PASS'in s
prior=pathlib.Path(r['outputDirectory'])/'saved-2-true';game=out/'game';shutil.copytree(prior/'game',game,copy_function=shutil.copyfile);config=out/'launch.properties';text=(prior/'launch.properties').read_text().replace(str(prior/'game').replace('\\','/'),str(game).replace('\\','/'));config.write_text(text)
pcclasses=out/'pc-observer-classes';run([root/'.deps/jdk-17.0.16+8/bin/javac.exe','-cp',jar,'-d',pcclasses,here/'PcStreamObserverAgentReference.java'],'compile-pc-observer-agent')
manifest=out/'pc-observer.mf';manifest.write_text('Manifest-Version: 1.0\nPremain-Class: org.ps4java.launch.PcStreamObserverAgentReference\nClass-Path: exact-target-agent.jar\n\n')
pcagent=out/'pc-observer.jar';run([root/'.deps/jdk-17.0.16+8/bin/jar.exe','--create','--file',pcagent,'--manifest',manifest,'-C',pcclasses,'.'],'package-pc-observer-agent')
c=list(next(x['command']for x in r['commands']if 'WorldHostDriver'in x['command']and 'saved-2-true'in ' '.join(x['command'])));c=[('-Xmx2048m' if x.startswith('-Xmx') else x.replace(str(prior),str(out)).replace(str(prior).replace('\\','/'),str(out).replace('\\','/')).replace(str(r['agent']['path']),str(jar)))for x in c];insert=max(i for i,x in enumerate(c)if x.startswith('-javaagent:'))+1;c.insert(insert,'-javaagent:'+str(pcagent));run(c,'exact-target-saved-world-and-normal-save-exit',360,out);text=(out/'minecraft.log').read_text();assert'All dimensions are saved'in text
stream=[json.loads(line.split('CHUNK_STREAM_META ',1)[1])for line in text.splitlines()if 'CHUNK_STREAM_META {'in line];assert stream and all(row['observerErrors']==0 for row in stream);assert any(row['trackedColumns']>0 for row in stream);assert 'minecraft:overworld'in text

assert all(b['paletteCacheJar'][k]==json.load(open(r['sourceBuild']['path']))['paletteCacheJar'][k]for k in ['bytes','sha256'])
result=dict(schema=1,status='exact_sparse_target_profile_policy_transition_classes_and_helper_passed_PC_real_game',outputDirectory=str(out),build=bind('artifacts/minecraft-c1-build-1.84-v5.json'),priorSourceMatchedPerformanceReference=bind('artifacts/game-performance-reference-1.81-v1.json'),replacedWithExactTargetClassBytes=replaced,commands=commands,agent=bind(jar),worldControl=bind(out/'world-control.json'),physicalPs4Tested=False)
path=root/'artifacts/game-exact-target-reference-1.84-v2.json';assert not path.exists();path.write_text(json.dumps(result,indent=2)+'\n');print(path)
