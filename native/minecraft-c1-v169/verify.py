"""Host semantics and integration policy checks; never a PS4 speed claim."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,os,subprocess,xml.etree.ElementTree as ET
from build import ROOT,HERE,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.69-v1.json';assert not target.exists()
 validation=json.loads((ROOT/'artifacts/hotspot-c1-validation-v8.json').read_text());out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.69')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 xml=out/'host-c1.xml';cmd=[str(ROOT/'.deps/jdk-17.0.16+8/bin/java.exe'),'-Xms8m','-Xmx1024m','-XX:+UseSerialGC','-XX:ActiveProcessorCount=3','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=1000','-XX:ReservedCodeCacheSize=64m','-XX:InitialCodeCacheSize=4m','-XX:-SegmentedCodeCache','-XX:UseAVX=0','-XX:-UseFMA','-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-Dps4java.c1.hostReference=true','-cp',validation['probeJar']['path'],'org.ps4java.perf.C1Validation']
 p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/'host.log';log.write_text(p.stdout+p.stderr,encoding='utf-8');assert not p.returncode,str(log)
 result=json.loads(next(l.split(' ',1)[1]for l in p.stdout.splitlines()if l.startswith('C1_EXPANDED_HOST ')));assert result['stages']==7 and result['checksum']==531600759969 and result['targetNativeInspection']is False
 records=[r.attrib for r in ET.parse(xml).iter('nmethod')]
 for m in validation['methods']:
  matches=[r for r in records if r.get('method')=='org.ps4java.perf.C1Validation '+m['name']+' '+m['descriptor']]
  if m['id']==15:assert not matches
  else:assert matches and all(r.get('compiler')=='c1'and r.get('level')=='1'for r in matches),m['name']
 report=json.loads((ROOT/'artifacts/minecraft-c1-build-1.69-v1.json').read_text());generated=Path(report['outputDirectory']);bootstrap=(generated/'zero_bootstrap_gpu.cpp').read_text();main=(generated/'main.c').read_text()
 assert '-Xmx1024m'in bootstrap and 'ReservedCodeCacheSize=64m'in bootstrap and 'compileonly'not in bootstrap
 assert '-Dps4java.launch.mode=interactive'in bootstrap and '-Dps4java.world.diagnostic.seconds='not in bootstrap
 assert 'world_diagnostic_recovery'not in main and 'deliberate_isolated_world_diagnostic_recovery'not in main
 assert 'zero_fastbits'not in bootstrap and 'performance_benchmarks'not in main+bootstrap
 assert bootstrap.index('r->code=ps4java_c1_game_preflight(env,stage);')<bootstrap.index('ps4java_gpu_java_world_io(env,stage)')
 assert 'C1GameTelemetry.sample(client.getClass())'in(generated/'WorldPerformanceObserver.java').read_text()
 assert report['changedArchiveMembers']==['zero-hotspot-primitives.o']and report['archiveMemberCount']==571
 # Retain all actual game prerequisites in their existing order.
 old=json.loads((ROOT/'artifacts/gpu-java-window-build-1.64.json').read_text());before=(Path(old['outputDirectory'])/'zero_bootstrap_gpu.cpp').read_text()
 import re
 checks=lambda t:re.findall(r'if\(!r->code\)r->code=(ps4java_gpu_java_\w+)\(',t)
 assert checks(before)==checks(bootstrap)
 # Public/private byte and JNI failure tests remain valid; no change to the
 # v8 harness or native FPE classifier is needed for game integration.
 outcome=dict(schema=1,status='host_semantics_C1_codegen_and_actual_game_integration_policy_checked',hostResult=result,hostLog=bind(log),hostCompilationXml=bind(xml),compiledValidationMethods=15,interpretedReferenceExcluded=True,unrestrictedCompilation=True,nativeMetadataInspectionsSkippedOnHost=True,gameBuild=bind(ROOT/'artifacts/minecraft-c1-build-1.69-v1.json'),unchangedPregameEntryPoints=checks(bootstrap),archiveDeltaMembers=report['changedArchiveMembers'],interactiveUntimed=True,command=cmd,script=bind(__file__),ps4PerformanceClaimed=False)
 target.write_text(json.dumps(outcome,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),hostResult=result,methods=15)))
if __name__=='__main__':main()
