"""Record the actual 1.72 startup failure without converting it to a crash."""
import json
from pathlib import Path
from build import ROOT, bind

def main():
    target = ROOT / 'artifacts/minecraft-c1-1.72-outcome-v1.json'
    assert not target.exists()
    receipt = Path('D:/PS4-Java-Builds/minecraft-c1-console-1.72/run-20261022T094346491791Z/receipt.json')
    r = json.loads(receipt.read_text())
    assert r['runId'] == '2007281' and r['collectionErrors'] == []
    assert all(row['stable'] for row in r['snapshots'])
    trace_path = receipt.parent / 'v172-2007281-trace.jsonl'
    trace = [json.loads(line) for line in trace_path.read_text().splitlines()]
    assert trace[-3:] == [dict(operation='worker-stack-query', stage=0, code=0), dict(operation='worker-joined', stage=0, code=85), dict(operation='shell-exit-request', stage=0, code=85)]
    summary = r['records']['summary.json']
    assert summary['code'] == 85 and summary['workerJoined'] is True and summary['stackBytes'] == 8388608
    assert not any('javaStage' in row for row in trace)
    source = Path(json.loads((ROOT / 'artifacts/minecraft-c1-build-1.72-v3.json').read_text())['outputDirectory']) / 'main.c'
    report = dict(schema=1, appVersion='1.72', buildId=r['buildId'], packageSha256=r['packageSha256'],
        runId=r['runId'], evidence=bind(receipt), rawFiles=r['files'], source=bind(source),
        observedOutcome='controlled_shell_return_before_Java_bootstrap', nativeCrashObserved=False,
        failureCode=85, failureMeaning='OpenOrbis ECANCELED; not-started worker sentinel',
        cause='worker_code initialized ECANCELED; normal mode skips developer suite that assigned it; all subsequent !worker_code gates stay false; joined worker reports85 and shell exit is explicitly requested',
        stackQueryPassed=True, queriedWorkerStackBytes=8388608, jvmStarted=False,
        minecraftStarted=False, watchdogExpired=False, performanceMeasurementAvailable=False,
        audioMeasurementAvailable=False, heapIncreaseConsoleValidated=False,
        traceTimestampsAvailable=False, startupRunIdentifierIsProcessClockUs=r['runId'],
        explanation='The trace has no per-operation timestamps. Do not invent elapsed timings; the ordered stack success, joined status85 and explicit shell exit establish the startup path.',
        correction='Initialize orchestration status to0 only after worker stack validation, before optional developer suite. Required checks and failure propagation retained.',
        previous172ConsoleFeaturesStillUnverified=True)
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(str(target))

if __name__ == '__main__': main()
