"""Architecture-selection regression, real Java references and policy checks."""
from pathlib import Path
from datetime import datetime,timezone
import copy,importlib.util,json,os,subprocess,sys,unittest,io
from build import ROOT,HERE,LLVM,JDK,bind
from evidence import suite,dispatch,game_sample,strict

class EvidenceTests(unittest.TestCase):
 def test_prior_suite_preserved(self):
  r=json.loads(Path('D:/PS4-Java-Builds/c1-console-1.68/run-20261022T032953593943Z/receipt.json').read_text());rows=copy.deepcopy(r['validation']);rows[0]['appVersion']='1.70';identity=dict(appVersion='1.70',buildId=r['buildId'],runId=r['runId']);self.assertTrue(suite(rows,identity)['suiteVerified'])
  for index in range(1,len(rows)):
   bad=copy.deepcopy(rows);bad.pop(index);self.assertFalse(suite(bad,identity)['suiteVerified'])
 def test_dispatch_missing_corrupt_types(self):
  d=dict(buildId='fixture');run='123';rows=[dict(appVersion='1.70',buildId='fixture',runId='123',event='begin'),dict(event='result',code=0,result=1,checks=16392,nullChecks=3,checksum=2503898681344,methodStatuses=[31,31,31],exception=False)]
  self.assertTrue(dispatch(rows,d,run));self.assertFalse(dispatch(rows[:1],d,run));self.assertFalse(dispatch(rows+rows,d,run))
  for key in rows[1]:
   bad=copy.deepcopy(rows);bad[1].pop(key);self.assertFalse(dispatch(bad,d,run),key)
  for key,value in [('code',False),('result',True),('checks',16391),('checksum',0),('methodStatuses',[31,31,1]),('exception',True)]:
   bad=copy.deepcopy(rows);bad[1][key]=value;self.assertFalse(dispatch(bad,d,run),key)
 def test_wrong_build_and_json(self):
  for raw in ('{"x":1,"x":2}','{"x":NaN}'):
   with self.assertRaises(ValueError):strict(raw)
  self.assertFalse(dispatch([{},{}],dict(buildId='x'),'1'))

def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.70-v1.json';assert not target.exists()
 b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.70-v1.json').read_text());out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.70')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(cmd,label):
  cmd=list(map(str,cmd));p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 # The updated full-rebuild source inventory matches the upstream architecture
 # exclusion. It rejects the original three members as well as synthetic names.
 spec=importlib.util.spec_from_file_location('amd64_source_policy',ROOT/'native/hotspot-c1-orbis-v10/source_policy.py');policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
 core=json.loads((ROOT/'artifacts/hotspot-c1-orbis-core-v5.json').read_text());bad=[u['member']for u in core['units']if not policy.amd64_source(u['source']['path'])]
 successful_bad=[u['member']for u in core['units']if not u['exitCode']and not policy.amd64_source(u['source']['path'])]
 assert sorted(successful_bad)==sorted(b['removedWrongArchitectureMembers'])
 assert all(not policy.amd64_member(m)for m in bad)
 for name in ('vtableStubs_x86_32.cpp','universalNativeInvoker_x86_32.cpp','future_x86_32.cpp'):assert not policy.amd64_source(name)
 for name in ('vtableStubs_x86_64.cpp','sharedRuntime_x86_64.cpp','c1_LIRAssembler_x86.cpp'):assert policy.amd64_source(name)
 assert b['duplicateStrongSymbolsAfter']=={}and b['archiveMemberCount']==568 and b['changedArchiveMembers']==[]and len(b['retainedMembersByteIdentical'])==568
 assert 'JVM_EXCLUDE_PATTERNS += x86_32'in(ROOT/'.deps/openjdk17-bsd/make/hotspot/lib/CompileJvm.gmk').read_text()
 # Verify actual target game-method descriptor from the untouched signed JAR.
 original=json.loads((ROOT/'artifacts/gpu-java-window-build-1.64.json').read_text());client=original['entryClient'];assert bind(client['path'])==client
 text=run([JDK/'javap.exe','-p','-classpath',client['path'],'enn'],'original-signed-game-descriptor');assert 'private void f(boolean);'in text
 generated=Path(b['outputDirectory']);boot=(generated/'zero_bootstrap_gpu.cpp').read_text();main=(generated/'main.c').read_text();status=(generated/'game_status.cpp').read_text()
 assert 'GetMethodID(minecraft,"f","(Z)V")'in status and 'ps4java_c1_dispatch_validate(env,stage)'in status
 assert 'compileonly'not in boot and '-Dps4java.launch.mode=interactive'in boot and '-Xmx1024m'in boot and 'ReservedCodeCacheSize=64m'in boot
 assert 'world_diagnostic_recovery'not in main and 'performance_benchmarks'not in boot+main
 assert 'zero_fastbits'not in boot
 # Original seven-phase semantics and real C1 records remain required.
 v=json.loads((ROOT/'artifacts/hotspot-c1-validation-v8.json').read_text());xml=out/'suite-c1.xml'
 text=run([JDK/'java.exe','-Xms8m','-Xmx1024m','-XX:+UseSerialGC','-XX:ActiveProcessorCount=3','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=1000','-XX:ReservedCodeCacheSize=64m','-XX:InitialCodeCacheSize=4m','-XX:-SegmentedCodeCache','-XX:UseAVX=0','-XX:-UseFMA','-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-Dps4java.c1.hostReference=true','-cp',v['probeJar']['path'],'org.ps4java.perf.C1Validation'],'original-seven-phase-host-C1')
 host=json.loads(next(l.split(' ',1)[1]for l in text.splitlines()if l.startswith('C1_EXPANDED_HOST ')));assert host['stages']==7 and host['checksum']==531600759969 and host['targetNativeInspection']is False
 import xml.etree.ElementTree as ET
 records=[e.attrib for e in ET.parse(xml).iter('nmethod')]
 for m in v['methods']:
  rows=[r for r in records if r.get('method')=='org.ps4java.perf.C1Validation '+m['name']+' '+m['descriptor']]
  if m['id']==15:assert not rows
  else:assert rows and all(r.get('compiler')=='c1'and r.get('level')=='1'for r in rows),m['name']
 # Re-run the previously validated startup/recovery policy executables.
 oldpolicy=json.loads((ROOT/'artifacts/minecraft-interactive-policy-v1.json').read_text());policy_logs=[]
 for i,c in enumerate(oldpolicy['commands'][1:]):policy_logs.append(run(c['command'],'interactive-policy-'+str(i)))
 stream=io.StringIO();tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EvidenceTests));assert tests.wasSuccessful(),stream.getvalue();(out/'reader-tests.log').write_text(stream.getvalue())
 report=dict(schema=1,status='architecture_regression_host_dispatch_seven_phase_C1_and_interactive_policy_checked',architectureSelectionVerified=True,removed32BitSources=bad,remainingStrongDuplicates=0,unchangedArchiveMembers=568,compiledValidationMethods=15,hostSuite=host,hostSuiteXml=bind(xml),hostDispatchChecks=16392,hostDispatchNullChecks=3,hostDispatchC1Methods=b['dispatchHostC1Methods'],newReaderTests=tests.testsRun,newReaderLog=bind(out/'reader-tests.log'),nativeInspectionSkippedOnHost=True,policyLogs=policy_logs,gameDescriptor='enn.f(Z)V',signedClient=client,build=bind(ROOT/'artifacts/minecraft-c1-build-1.70-v1.json'),sourcePolicy=bind(ROOT/'native/hotspot-c1-orbis-v10/source_policy.py'),upstreamPolicy=bind(ROOT/'.deps/openjdk17-bsd/make/hotspot/lib/CompileJvm.gmk'),commands=commands,builder=bind(__file__),consoleTested=False,minecraftPerformanceClaimed=False)
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),architectureSelectionVerified=True,hostDispatchChecks=16392,sevenPhasesPassed=True)))
if __name__=='__main__':main()
