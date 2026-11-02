"""Real Netty roundtrip, BSD/JNI failure fixtures, trace replay and C1 gates."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,importlib.util,json,os,re,subprocess,xml.etree.ElementTree as ET
from build import ROOT,HERE,LLVM,JDK,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-world-reference-1.71-v1.json';assert not target.exists()
 b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.71-v1.json').read_text());generated=Path(b['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-world-reference-1.71')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(cmd,label):
  cmd=list(map(str,cmd));p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True);return p.stdout
 package=json.loads((ROOT/'artifacts/gpu-java-package-1.64.json').read_text());libs=Path(package['outputDirectory'])/'package/runtime/minecraft-libs'
 cp=os.pathsep.join([str(generated/'ps4-netty-world-probe.jar'),str(out/'classes')]+[str(p)for p in libs.glob('netty-*.jar')])
 dll=out/'network-fixture.dll'
 run([LLVM/'clang++.exe','-shared','-O2','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',ROOT/'native/openjdk',HERE/'network_fixture.cpp','-o',dll,'-lwinpthread'],'host-native-JNI-fixture')
 run([JDK/'javac.exe','-cp',cp,'-d',out/'classes',HERE/'NetworkFixture.java'],'host-fixture-Java')
 text=run([JDK/'java.exe','-cp',cp,'org.ps4java.launch.NetworkFixture',dll],'native-layout-query-and-six-failures');assert 'NETWORK_FIXTURE_PASS checks=19' in text
 netty=[]
 for mode in [0,1,2,3,4,5,6]:
  text=run([JDK/'java.exe','-Dio.netty.noUnsafe=true','-cp',cp,'org.ps4java.launch.NetworkFixture',dll,str(mode)],'actual-Netty-roundtrip-mode-'+str(mode))
  row=json.loads(next(x.split(' ',1)[1]for x in text.splitlines()if x.startswith('REAL_MINECRAFT_NETTY ')))
  assert row['roundtrip']is True and row['distinctChannelIds']is True
  assert row['enumeration']==('native_enumeration_returned'if mode==0 else'SocketException_native_enumeration_unavailable')
  netty.append(dict(fixtureMode=mode,result=row,hostSyntheticNativeData=True))
 # Check actual generated phase-filter code and replay the complete 1.70 trace.
 traceDll=out/'phase-filter.dll';run([LLVM/'clang.exe','-shared',generated/'phase_trace.c','-Wl,--export-all-symbols','-o',traceDll],'host-phase-filter')
 lib=ctypes.CDLL(str(traceDll));keep=lib.ps4java_phase_trace_keep;keep.argtypes=[ctypes.c_char_p];keep.restype=ctypes.c_int
 for label in [b'Zero VM phase 17',b'C1 VM phase 18']:
  for i in range(1,8193):assert bool(keep(label))==(i<=4 or i&(i-1)==0),(label,i)
 for label in [None,b'',b'failure',b'C1 VM phase 0001',b'C1 VM phase 4096',b'C1 VM phase -1',b'C1 VM phase 20 invalid',b'C1 VM phase 18 returned']:
  for i in range(32):assert keep(label)==1,label
 receipt=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.70/run-20261022T051332088372Z/receipt.json');r=json.loads(receipt.read_text())
 trace=next(Path(x['path'])for x in r['files']if Path(x['path']).name=='v170-'+r['runId']+'-trace.jsonl');rows=[json.loads(x)for x in trace.read_bytes().splitlines()]
 # New DLL instance keeps replay counters independent of predicate tests.
 replay=out/'phase-replay.dll';replay.write_bytes(traceDll.read_bytes());k=ctypes.CDLL(str(replay)).ps4java_phase_trace_keep;k.argtypes=[ctypes.c_char_p];k.restype=ctypes.c_int
 counts={'input':len(rows),'kept':0,'functional':0,'functionalRetained':0}
 for row in rows:
  label=row.get('javaStage','');retained=bool(k(label.encode()));counts['kept']+=retained
  if not re.fullmatch(r'(?:Zero|C1) VM phase (?:0|[1-9][0-9]*)',label):counts['functional']+=1;counts['functionalRetained']+=retained
 assert counts['functional']==counts['functionalRetained'] and counts['kept']<counts['input']/10,counts
 # Fixed-work checksum and explicit worker-count bounds; host timings are not PS4 predictions.
 xml=out/'cpu-c1.xml';text=run([JDK/'java.exe','-XX:TieredStopAtLevel=1','-Xbatch','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-Dps4java.allowed.cores=6','-cp',generated/'ps4-real-minecraft-launch.jar','org.ps4java.launch.CpuScaling'],'host-3-through-6-worker-kernel')
 scaling=[json.loads(x.split(' ',1)[1])for x in text.splitlines()if x.startswith('REAL_MINECRAFT_CPU_SCALING ')];assert [x['workers']for x in scaling]==[3,4,5,6] and len({x['checksum']for x in scaling})==1
 compiled=[x.attrib for x in ET.parse(xml).iter('nmethod')if x.get('method')=='org.ps4java.launch.CpuScaling compiledKernel (I)J'];assert compiled and all(x['compiler']=='c1'for x in compiled)
 # Preserve the same existing C1 exception/GC/thread/dispatch and untimed-game gates.
 scope={'__name__':'prior_reference','__file__':str(HERE/'verify.py')};old=(ROOT/'native/minecraft-c1-v170/verify.py').read_text().replace('1.70','1.71');exec(compile(old,str(HERE/'verify.py'),'exec'),scope);scope['main']()
 report=dict(schema=1,status='real_original_Netty_local_roundtrip_JNI_ABI_failure_fixtures_trace_and_CPU_reference_pass',build=bind(ROOT/'artifacts/minecraft-c1-build-1.71-v1.json'),preservedC1Reference=bind(ROOT/'artifacts/minecraft-c1-reference-1.71-v1.json'),networkFixtureChecks=19,networkFixtureNativeData='host_only_synthetic_not_target_enumeration_evidence',nettyRoundtrips=netty,traceReplay=counts,traceInput=bind(trace),tracePredicateChecks=16672,allFunctionalTraceRecordsRetained=True,gameSaveFsyncBehaviorChanged=False,hostCpuScaling=scaling,hostKernelC1Methods=compiled,hostTimingsNotConsolePerformance=True,heapMiB=1024,cpuMaximumExperiment=4,affinityChanged=False,consoleTested=False,commands=commands,sources=[bind(HERE/n)for n in ['NetworkFixture.java','network_fixture.cpp','verify.py']])
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),traceReplay=counts,roundtrips=len(netty))))
if __name__=='__main__':main()
