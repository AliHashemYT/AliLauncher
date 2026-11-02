from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from common import ROOT,HERE,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def main():
 target=ROOT/'artifacts/mesh-cache-reference-1.84-v5.json';assert not target.exists();bp=ROOT/'artifacts/minecraft-c1-build-1.84-v7.json';b=json.loads(bp.read_text());out=Path('D:/PS4-Java-Builds/mesh-cache-reference-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ)
 for name in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(name,None)
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout or label+' passed',flush=True);return r.stdout
 fixtures={
 'cls':'public interface cls {}',
 'clp':'public interface clp extends cls {}',
 'LightWorld':'public class LightWorld implements clp {public LightWorld(){}}',
 'gu':'public class gu {private final long key;public gu(long k){key=k;}public long a(){return key;}}',
 'dcb':'public class dcb {public dcb(){}public float f(cls w,gu p){fjv.aoCalls++;return fjv.expectedAo(p.a());}}',
 'ac':'public class ac {public static <T>T a(java.util.function.Supplier<T>s){return s.get();}}',
 'fjv':'''public class fjv {public static long lightCalls,aoCalls;public static int epoch;public static int a(clp w,dcb s,gu p){lightCalls++;return expectedLight(p.a());}public static int expectedLight(long key){return (int)((key^(key>>>32))*31+epoch*17)&0xffffff;}public static float expectedAo(long key){return ((int)(key^(key>>>12))+epoch*7&15)/16f;}}'''}
 for name,text in fixtures.items():(out/(name+'.java')).write_text(text)
 oldref=json.loads((ROOT/'artifacts/game-exact-target-reference-1.82-v1.json').read_text());prior=json.loads((ROOT/'artifacts/game-performance-reference-1.81-v1.json').read_text())
 config=(Path(prior['outputDirectory'])/'launch.properties')
 if not config.exists():config=Path(prior['outputDirectory'])/'saved-2-true/launch.properties'
 properties=dict(x.split('=',1)for x in config.read_text().splitlines()if '='in x);fastutil=next(v for k,v in properties.items()if k.startswith('library.')and 'fastutil' in v)
 jar=Path(b['observerJar']['path']);cp=str(jar)+';'+fastutil;exports=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED']
 run([JDK/'javac.exe',*exports,'-cp',cp,'-d',out,HERE/'MeshCacheReference.java',*[out/(n+'.java')for n in fixtures]],'compile-actual-cache-method-reference')
 game=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar'
 text=run([JDK/'java.exe','-Xverify:all','-Xms512m','-Xmx2048m','-XX:TieredStopAtLevel=1','-XX:CICompilerCount=1',*exports,'-cp',str(out)+';'+cp,'org.ps4java.launch.MeshCacheReference',game],'actual-original-and-patched-cache-execution')
 assert'MESH_CACHE_REFERENCE_PASS'in text
 result=dict(schema=1,status='actual_original_and_transformed_vanilla_cache_methods_bit_exact_with_reduced_provider_work_PC',build=bind(bp),outputDirectory=str(out),commands=commands,fixtures=[bind(out/(n+'.java'))for n in fixtures],source=bind(HERE/'MeshCacheReference.java'),physicalPs4FpsImprovementProven=False,scope='Original cache classes and transformed classes execute with controlled world/light provider boundaries and nest-host metadata removed solely for isolation. Includes disabled fallback, negative positions, tile aliases, invalidation, raw AO float bits and parallel worker isolation; not full visual/lighting or native PS4 performance proof.')
 target.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
