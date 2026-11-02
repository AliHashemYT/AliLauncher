"""Bind the read-only physical baseline analysis and exercise the next producer's parser."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys

target=ROOT/'artifacts/launcher-streaming-analysis-reference-2.08-v2.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/streaming-analysis-2.08')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
outcomePath=ROOT/'artifacts/native-launcher-2.07-outcome-v1.json';baseline=json.loads(outcomePath.read_text());collection=Path(baseline['collection']['path']).parent
parser=ROOT/'scripts/analyze-streaming-benchmark-208.py';commands=[]
def run(source,destination):
 c=[sys.executable,str(parser),str(source),str(destination)];r=subprocess.run(c,capture_output=True,text=True,timeout=60);commands.append(dict(command=c,exitCode=r.returncode));assert not r.returncode,r.stderr;return json.loads(destination.read_text())
realPath=out/'physical-206-analysis.json';real=run(collection,realPath);observed=next(r for r in real['reports']if r['runId']==baseline['runId'])
assert observed['requestedExitCode']==0 and observed['allocationFailures']==0 and observed['badJsonRecords']==0
assert observed['glErrorMessageCounts']['GL_INVALID_VALUE']==0
assert max(r.get('mesh',{}).get('resizes',0)for r in observed['gpuStorageWindows'])==347
fixture=out/'synthetic-207';runDir=fixture/'123';runDir.mkdir(parents=True);(fixture/'receipt.json').write_text('{"synthetic":true}')
(runDir/'v208-123-minecraft.log').write_text('GPU_STORAGE {"mesh":{"resizes":17,"copyBytes":18407424,"paddingFallbacks":1}}\nGPU_STORAGE malformed\nGPU_STORAGE {bad}\n')
(runDir/'v208-123-telemetry.jsonl').write_text('{"gpuDriverBudget":{"allocationFailures":7}}\n')
(runDir/'v208-123-minecraft-exit.json').write_text('{"requestedExitCode":0}')
fixturePath=out/'synthetic-207-analysis.json';test=run(fixture,fixturePath)['reports'][0]
assert test['producer']=='v208' and test['allocationFailures']==7 and test['badJsonRecords']==1 and test['gpuStorageWindows'][0]['mesh']['paddingFallbacks']==1
target.write_text(json.dumps(dict(schema=1,build=bind(ROOT/'artifacts/native-launcher-build-2.08-v1.json'),parser=bind(parser),source=bind(Path(__file__)),outcome=bind(outcomePath),collection=baseline['collection'],analysis=bind(realPath),syntheticReference=bind(fixturePath),commands=commands,physicalBaselineRunId=baseline['runId'],counterFallbackAndMalformedOutputTestPassed=True,physical207Observed=True,physical208Observed=False,matchedPs4SpeedupClaimed=False,inclusiveConcurrentStageCpuNotCriticalPathTime=True),indent=2)+'\n');print(target)
