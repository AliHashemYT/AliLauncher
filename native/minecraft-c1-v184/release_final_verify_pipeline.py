from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from common import ROOT,HERE,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
target=ROOT/'artifacts/chunk-stream-reference-1.84-v3.json';assert not target.exists();bp=ROOT/'artifacts/minecraft-c1-build-1.84-v6.json';b=json.loads(bp.read_text());out=Path('D:/PS4-Java-Builds/chunk-stream-reference-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ)
for name in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(name,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout or label+' passed',flush=True);return r.stdout
fixtures={
 'eie':'public class eie {public static class a {public boolean l(){return false;}public boolean m(){return false;}public int a(){return 128;}public int n(){return 24;}}public static class b {public b(){}public a c(){return new a();}}}',
 'aii':'public class aii {public aii(){}}',
 'cmm':'public class cmm {final String key;public cmm(String k){key=k;}public String ac(){return key;}}',
 'clt':'public class clt {public final int e,f;public clt(int x,int z){e=x;f=z;}}',
 'ddx':'public class ddx {final clt p;public ddx(clt p){this.p=p;}public clt f(){return p;}}',
 'ahp':'public class ahp {final clt p;public ahp(clt p){this.p=p;}public clt j(){return p;}}',
 'ahr':'public class ahr {public final cmm q;public ahr(cmm w){q=w;}}',
 'feu':'public class feu {public final cmm e;public feu(cmm w){e=w;}}',
 'gu':'public class gu {public int u(){return 0;}public int v(){return 64;}public int w(){return 0;}}',
 'fmp':'''public class fmp {public final cmm o;public fmp(cmm w){o=w;}public int b(){return 1;}public int c(){return 0;}public int d(){return 3;}public static class c {public final fmp d;public c(fmp b){d=b;}public gu f(){return new gu();}public static class b {public final c f;public b(c s){f=s;}}}}'''}
for name,text in fixtures.items():(out/(name+'.java')).write_text(text)
prior=json.loads((ROOT/'artifacts/game-performance-reference-1.81-v1.json').read_text());config=Path(prior['outputDirectory'])/'saved-2-true/launch.properties';properties=dict(x.split('=',1)for x in config.read_text().splitlines()if '='in x);dfu=next(v for k,v in properties.items()if k.startswith('library.')and'datafixerupper'in v)
cp=str(b['observerJar']['path'])+';'+dfu
run([JDK/'javac.exe','-cp',cp,'-d',out,HERE/'PipelineReference.java',*[out/(n+'.java')for n in fixtures]],'compile-actual-pipeline-reference')
libraries=[v for k,v in properties.items()if k.startswith('library.')and k!='library.count']
text=run([JDK/'java.exe','-Xverify:all','-cp',str(out)+';'+cp+';'+';'.join(libraries),'org.ps4java.launch.PipelineReference'],'actual-pipeline-event-correlation-and-bounds')
assert'PIPELINE_REFERENCE_PASS'in text
result=dict(schema=1,status='actual_pipeline_core_with_controlled_world_task_and_buffer_boundaries_PC_passed',build=bind(bp),outputDirectory=str(out),commands=commands,source=bind(HERE/'PipelineReference.java'),fixtureSources=[bind(out/(n+'.java'))for n in fixtures],hardwareGpuExecuted=False,scope='Exercises actual dimension/coordinate adapters, weak queued-task matching, nested TLS restoration, buffer upload association, post-decode draw gate, failed Either handling and bounded eviction. Does not prove actual GPU execution, physical output or latency gains.')
target.write_text(json.dumps(result,indent=2)+'\n')
