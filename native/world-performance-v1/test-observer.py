from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();data=p.read_bytes();return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def main():
 target=ROOT/'artifacts/minecraft-world-observer-reference-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-observer-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);env.pop('_JAVA_OPTIONS',None);jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=120);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,p;return r.stdout
 classes=out/'classes';classes.mkdir();v2=HERE/'v2';sources=[v2/'RealMinecraftStart.java',v2/'WorldPerformanceObserver.java',HERE/'WorldDiagnosticPolicy.java',HERE/'FloatBitsProbe.java']
 reference=json.loads((ROOT/'artifacts/minecraft-world-java-reference-v1.json').read_text());compile=list(next(r['command'] for r in reference['commands'] if 'javac' in r['command'][0]));compile[compile.index('-d')+1]=str(classes);compile=compile[:-1]+list(map(str,sources));run(compile,'compile-actual-target-modules')
 fixtures=[v2/'WorldObserverReference.java',v2/'euw.java',v2/'euq.java',HERE/'eub.java',HERE/'ais.java',HERE/'aiq.java'];run([jdk/'javac.exe','-cp',classes,'-d',classes,*fixtures],'compile-host-layout-fixtures')
 text=run([jdk/'java.exe','-ea','-Xint','-cp',classes,'org.ps4java.launch.WorldObserverReference'],'actual-host-reference');checks=json.loads(re.search(r'WORLD_OBSERVER_REFERENCE (\{.*\})',text)[1])['checks'];assert checks==59
 text=run([jdk/'java.exe','-Xint','-cp',classes,'org.ps4java.launch.FloatBitsProbe'],'actual-host-bits-reference');bit=json.loads(re.search(r'REAL_MINECRAFT_BIT_BENCH (\{.*\})',text)[1]);assert bit['checks']==96
 old=(ROOT/'native/minecraft-world-v1/RealMinecraftStart.java').read_text(encoding='utf-8');new=(v2/'RealMinecraftStart.java').read_text(encoding='utf-8')
 def provider(t):return t[t.index('    private static AutoCloseable openGlProvider'):t.index('    public static int run(')]
 assert provider(old)==provider(new);assert 'Thread.getAllStackTraces()' not in new;assert 'Thread.getAllStackTraces()' not in (v2/'WorldPerformanceObserver.java').read_text(encoding='utf-8')
 result=dict(schema=1,status='target_module_compiled_sparse_world_observer_and_bounded_mode_host_reference',outputDirectory=str(out),checks=checks,rawBitsChecks=96,hostBitsMeasurements=bit,source=bind(v2/'WorldPerformanceObserver.java'),bridgeSource=bind(v2/'RealMinecraftStart.java'),policySource=bind(HERE/'WorldDiagnosticPolicy.java'),benchmarkSource=bind(HERE/'FloatBitsProbe.java'),fixtureSources=[bind(p) for p in fixtures],test=bind(__file__),originalBridge=bind(ROOT/'native/minecraft-world-v1/RealMinecraftStart.java'),targetImageBuild=bind(ROOT/'artifacts/java-minecraft-world-image-v3.json'),providerBodyPreserved=True,originalGameArgumentsPreserved=True,allThreadStackCollectionRemoved=True,serverThreadPrioritized=True,threadSamplesMax=8,stackFramesMax=12,threadSampleSeconds=30,metricSeconds=10,interactiveNeverTimedOut=True,worldDiagnosticStopIsCooperative=True,nativeRecoveryNeededIfStopStalls=True,hostFixturesAreNotMinecraft=True,consoleTested=False,performanceImprovementMeasuredOnPs4=False,commands=commands)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),checks=checks)),flush=True)
if __name__=='__main__':main()
