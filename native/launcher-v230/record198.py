from common import ROOT,bind
from pathlib import Path
import json

base=Path('H:/PS4-Java-Builds/native-launcher-console-1.98/all-20261023T175312615915Z')
target=ROOT/'artifacts/native-launcher-1.98-outcome-v1.json';assert not target.exists()
run='1792777803187181';prefix=base/run/('v198-'+run)
failure=Path(str(prefix)+'-minecraft.log.failure');text=failure.read_text()
assert "provided by 'advanced_runtime_resource_pack'" in text and 'CITResewnConfig.read' in text and 'FileInputStream.open0' in text and 'No file descriptors available' in text
summary=json.loads(Path(str(prefix)+'-summary.json').read_text());assert summary['code']==92 and summary['javaGpu']['destroyCode']==0
trace=[json.loads(x)for x in Path(str(prefix)+'-trace.jsonl').read_text().splitlines()]
files=[bind(Path(str(prefix)+suffix))for suffix in ['-summary.json','-trace.jsonl','-minecraft.log','-minecraft.log.failure','-vm-output.log','-fault.json','-file-budget.jsonl']]
budget=[json.loads(x)for x in Path(str(prefix)+'-file-budget.jsonl').read_text().splitlines()]
vanilla='1792777870187062';vanillaLog=base/vanilla/f'v198-{vanilla}-minecraft.log';vanillaText=vanillaLog.read_text()
assert 'actual_title_screen_stable_no_loading_overlay' in vanillaText and 'Reloading ResourceManager: vanilla' in vanillaText
report=dict(schema=1,status='physical_FO_prelaunch_Java_failure_separate_Vanilla_title',collection=bind(base/'receipt.json'),runId=run,evidence=files,
 firstFatal='CIT Resewn Mixin plugin class initialization: FileInputStream.open0 on existing citresewn.json reports No file descriptors available; wrapped as ARRP preLaunch entrypoint error',
 javaVmCreated=True,javaVmDestroyedNormally=True,bridgeCode=92,nativeSignalRecordEmpty=Path(str(prefix)+'-fault.json').stat().st_size==0,
 beforeMojang=True,previousYosbrCopyExceptionAbsent='UnixCopyFile.copyFile' not in text,
 fdEvidence=budget,preciseFailingKernelDescriptorCountKnown=False,fdExhaustionLayerEstablished=False,
 failureProcessEvents=[row for row in trace if row.get('operation')in ['startup-display-open','worker-joined','startup-display-end','shell-exit-request']],
 loadingScreenNativeOpenAndCloseReturnedZero=True,loadingScreenPhysicallyReportedVisible=False,
 separateVanilla=dict(runId=vanilla,log=bind(vanillaLog),titleStableObserved=True,fabricEvidence=False,exitNotEstablished=True),
 userReport='Fabulously Optimized no work still',physicalFOTitleOrGameplay=False,
 diagnosticLimit='Reported FileNotFoundException text establishes the first failure, but pre-Knot census of98 descriptors and RLIMIT13952 does not establish the actual failing descriptor count or the cause of that API error.')
target.write_text(json.dumps(report,indent=2)+'\n');print(target)
