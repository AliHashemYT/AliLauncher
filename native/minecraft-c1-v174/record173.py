"""Bind the kernel crash to app version, ELF symbols and actual game evidence."""
from pathlib import Path
import json,subprocess
from openal_build import ROOT,LLVM,bind

def main():
 target=ROOT/'artifacts/minecraft-c1-1.73-outcome-v1.json';assert not target.exists()
 directory=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.73/run-20261022T101719112219Z')
 receipt=directory/'receipt.json';r=json.loads(receipt.read_text());assert r['runId']=='2105001' and not r['collectionErrors']
 assert all(s['stable']for s in r['snapshots'])
 kernel=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.73/klog-20261022T102122126723Z/kernel.log');text=kernel.read_text()
 message='filesystem error: in current_path: call to getcwd failed: Function not implemented'
 assert message in text and "app_version='1.73'"in text and 'Java: Render thread'in text
 b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.73-v1.json').read_text());elf=b['executable']['path']
 nm=subprocess.check_output([str(LLVM/'llvm-nm.exe'),'-n',elf],text=True)
 symbol=int(next(line.split()[0]for line in nm.splitlines()if line.endswith(' orbis_report')),16);delta=0x1698a70-symbol
 addresses=[0x17c2c75,0x17ec6a2,0x17ec5e2,0x16e6500]
 command=[str(LLVM/'llvm-addr2line.exe'),'-f','-C','-i','-e',elf,*[hex(a-delta)for a in addresses]]
 symbols=subprocess.check_output(command,text=True)
 assert 'demangling_terminate_handler'in symbols and 'GetIntegerv(al::Device*'in symbols
 evidence=kernel.parent/'symbolized-openal-crash.txt';assert not evidence.exists();evidence.write_text(symbols)
 pre=json.loads((directory/'v173-2105001-pregame.json').read_text());metrics=[json.loads(l)for l in (directory/'v173-2105001-telemetry.jsonl').read_text().splitlines()]
 report=dict(schema=1,appVersion='1.73',runId=r['runId'],buildId=r['buildId'],packageSha256=r['packageSha256'],
  evidence=bind(receipt),rawFiles=r['files'],kernelLog=bind(kernel),kernelSymbolization=bind(evidence),symbolizationCommand=command,
  observedOutcome='native_uncaught_Cpp_filesystem_exception_terminates_render_thread',exception=message,
  targetError='SYSTEM_ILLEGAL_EXCEPTION_CODE 0xa002031a after native abort',
  nativeCall='OpenAL alcGetIntegerv(ALC_NUM_HRTF_SPECIFIERS_SOFT=0x1994) -> enumerateHrtfs -> EnumerateHrtf -> SearchDataFiles -> throwing current_path()',
  actualAlcFrameSymbolized=True,processLoadDelta=delta,jvmCreated=True,normalModeVerified=r['normalGameplayModeVerified'],
  legacyProbesSkipped=r['legacyProbesSkipped'],codeCacheVerified=r['codeCachePolicyVerified'],
  titleObserved=False,worldObserved=False,normalExit=False,watchdogExpired=False,nativeThreadFailureObserved=False,
  gpuTimeoutMessagesAlsoPresentInPriorGameplayRuns=True,gpuTimeoutEstablishedAsCause=False,
  jvmStartupMarkers=pre['runtimeMode']['startupMarkers'],
  heapRequestedMiB=1536,heapMaxObservedBytes=1556938752,heapSafeGameplayMaximumEstablished=False,
  nativeFramesPresented=max(m['frames']for m in metrics),nativeThreadResourcesAtLastSample=metrics[-1]['nativeThreadResources'],
  lastMemoryPools=metrics[-1]['memoryPools'],lastGpuCounters=metrics[-1]['gpuDriverBudget'],audioOpened=False,
  c1CompiledMethodsInVmObserved=True,actualGameRenderMethodCompiledByC1Observed=False,
  correction='Nonthrowing optional-directory lookup plus absolute ALSOFT_LOCAL_PATH=/app0/runtime. Preserve unsupported getcwd failure, configured HRTF enumeration and real mixer.',
  scope='App-specific kernel exception and ELF symbols identify native audio discovery abort. No title, sound, gameplay stability or matched performance result is claimed.')
 target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))

if __name__=='__main__':main()
