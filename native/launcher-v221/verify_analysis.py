"""Bind the read-only physical baseline analysis and exercise the next producer's parser."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys

target=ROOT/'artifacts/launcher-streaming-analysis-reference-2.21-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/streaming-analysis-2.21')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
outcomePath=ROOT/'artifacts/native-launcher-2.08-outcome-v1.json';baseline=json.loads(outcomePath.read_text());collection=Path(baseline['collection']['path']).parent
parser=ROOT/'scripts/analyze-streaming-benchmark-221.py';commands=[]
def run(source,destination):
 c=[sys.executable,str(parser),str(source),str(destination)];r=subprocess.run(c,capture_output=True,text=True,timeout=60);commands.append(dict(command=c,exitCode=r.returncode));assert not r.returncode,r.stderr;return json.loads(destination.read_text())
realPath=out/'physical-208-analysis.json';real=run(collection,realPath)
for session in baseline['sessions']:
 observed=next(r for r in real['reports']if r['runId']==session['runId'])
 assert observed['requestedExitCode']==-1 and observed['allocationFailures']==session['gpuBudget']['allocationFailures'] and observed['badJsonRecords']==0
 assert observed['glErrorMessageCounts']['GL_INVALID_VALUE']==0
fixture=out/'synthetic-207';runDir=fixture/'123';runDir.mkdir(parents=True);(fixture/'receipt.json').write_text('{"synthetic":true}')
(runDir/'v221-123-minecraft.log').write_text('GPU_STORAGE {"mesh":{"resizes":17,"copyBytes":18407424,"paddingFallbacks":1}}\nGPU_STORAGE malformed\nGPU_STORAGE {bad}\n')
(runDir/'v221-123-telemetry.jsonl').write_text('{"gpuDriverBudget":{"allocationFailures":7}}\n')
(runDir/'v221-123-minecraft-exit.json').write_text('{"requestedExitCode":0}')
fixturePath=out/'synthetic-207-analysis.json';test=run(fixture,fixturePath)['reports'][0]
assert test['producer']=='v221' and test['allocationFailures']==7 and test['badJsonRecords']==1 and test['gpuStorageWindows'][0]['mesh']['paddingFallbacks']==1
target.write_text(json.dumps(dict(schema=1,build=bind(ROOT/'artifacts/native-launcher-build-2.21-v2.json'),parser=bind(parser),source=bind(Path(__file__)),outcome=bind(outcomePath),collection=baseline['collection'],analysis=bind(realPath),syntheticReference=bind(fixturePath),commands=commands,physicalBaselineRunIds=[s['runId']for s in baseline['sessions']],counterFallbackAndMalformedOutputTestPassed=True,physical208Observed=True,physical209Observed=False,matchedPs4SpeedupClaimed=False,inclusiveConcurrentStageCpuNotCriticalPathTime=True),indent=2)+'\n');print(target)
