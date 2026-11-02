"""Bind the corrected candidate, its regression tests and full FTP readback."""
from pathlib import Path
from datetime import datetime, timezone
import json, os
from build import ROOT, HERE, bind, checked

def main():
    target = ROOT / 'artifacts/minecraft-c1-handoff-1.73-v1.json'
    assert not target.exists()
    bp = ROOT / 'artifacts/minecraft-c1-build-1.73-v1.json'
    rp = ROOT / 'artifacts/minecraft-c1-reference-1.73-v2.json'
    pp = ROOT / 'artifacts/minecraft-c1-package-1.73-v1.json'
    dp = ROOT / 'artifacts/minecraft-c1-delivery-1.73-v1.json'
    b, r, p, d = [json.loads(path.read_text()) for path in (bp, rp, pp, dp)]
    assert r['build'] == bind(bp) and p['sourceSession'] == bind(bp)
    assert b['buildId'] == p['buildId'] == d['buildId']
    assert d['transferVerified'] and d['package'] == p['package']
    assert d['packageReadback']['sha256'] == p['package']['sha256']
    checked(p['package']); checked(d['packageReadback']); checked(b['executable'])
    for command in r['commands']:
        checked(command['log'])
        assert command['exitCode'] == command['expectedExitCode']
    assert r['original172RegressionReproduced'] and r['actualWorkerChecks'] == 78
    parent = json.loads(checked(b['baseline']).read_text())
    assert b['activeJvmArchive'] == parent['activeJvmArchive']
    checked(b['activeJvmArchive'])
    assert b['archiveMemberCount'] == 568 and b['changedArchiveMembers'] == []
    payloads = {row['target']: row for row in p['payloads']}
    for name, expected in b['minecraftLaunchPayloads'].items():
        assert payloads[name]['actualBytes'] == expected['bytes']
        assert payloads[name]['actualSha256'] == expected['sha256']
    out = Path('D:/PS4-Java-Builds/minecraft-c1-handoff-1.73') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    paths = set()
    for folder in (HERE, Path(b['outputDirectory']), Path(p['outputDirectory']), Path(r['commands'][0]['log']['path']).parent):
        paths.update(path.resolve() for path in folder.rglob('*') if path.is_file() and '__pycache__' not in path.parts)
    paths.update(path.resolve() for path in (bp, rp, pp, dp, ROOT / 'artifacts/minecraft-c1-1.72-outcome-v1.json', ROOT / 'docs/native-orbiscraft-1.72-startup-and-1.73.md'))
    outcome = json.loads((ROOT / 'artifacts/minecraft-c1-1.72-outcome-v1.json').read_text())
    for row in [outcome['evidence']] + outcome['rawFiles']:
        checked(row); paths.add(Path(row['path']).resolve())
    records = [bind(path) for path in sorted(paths)]
    index = out / 'completed-output-index.json'
    index.write_text(json.dumps(dict(schema=1, files=records, ancestorHandoff=bind(ROOT / 'artifacts/minecraft-c1-handoff-1.72-v1.json')), indent=2) + '\n')
    report = dict(schema=1, status='worker_handoff_regression_corrected_candidate_delivered_console_pending',
        appVersion='1.73', buildId=b['buildId'], remotePath=d['remotePath'], package=p['package'],
        fullReadbackSha256=d['packageReadback']['sha256'], build=bind(bp), reference=bind(rp),
        packageReport=bind(pp), delivery=bind(dp), prior172Outcome=bind(ROOT / 'artifacts/minecraft-c1-1.72-outcome-v1.json'),
        completedOutputIndex=bind(index), actualWorkerChecks=78, actualWorkerCases=26,
        all568JvmArchiveMembersUnchangedFrom172=True, actualBridgePayloadUnchangedFrom172=True,
        normalMode='gameplay', legacyProbesDefault=False, normalGameplayTimer=False,
        confirmed172Cause='ECANCELED worker orchestration sentinel retained when developer suite skipped',
        prior171GameplayVerified=True, console173Started=False, console173StabilityVerified=False,
        consoleAudioVerified=False, consoleLargerHeapVerified=False, performanceImprovementMeasured=False,
        savesModified=False, consoleControlled=False, heap4GiBEnabled=False,
        nextAction='User manually installs1.73. Check title, Play Demo World without reset, movement/audio, Save and Quit, reload and normal Quit Game. On freeze leave open for live FTP collection. python native/minecraft-c1-v173/collect.py.')
    target.write_text(json.dumps(report, indent=2) + '\n')
    for row in records: os.chmod(row['path'], 0o444)
    os.chmod(index, 0o444); os.chmod(target, 0o444)
    print(json.dumps(dict(report=str(target), remote=d['remotePath'], sha256=p['package']['sha256'], filesPreserved=len(records))))

if __name__ == '__main__': main()
