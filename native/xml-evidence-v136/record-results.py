"""Record actual 1.36 partial results without manufacturing a passing receipt."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, importlib.util, json
ROOT = Path(__file__).resolve().parents[2]
RAW = Path('D:/PS4-Java-Builds/gpu-window-console-1.36-preflight/run-20261019T022008185562Z')

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as f: digest = hashlib.file_digest(f, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def main():
    target = ROOT/'artifacts/gpu-window-console-1.36-partial.json'
    progress = ROOT/'artifacts/launcher-progress-xml-1.36-console.json'
    assert not target.exists() and not progress.exists()
    delivery_path = ROOT/'artifacts/gpu-window-delivery-1.36.json'
    delivery = json.loads(delivery_path.read_text())
    capture = json.loads((RAW/'capture-report.json').read_text())
    assert delivery['transferVerified'] and capture['delivery'] == binding(delivery_path)
    reader_path = ROOT/'native/gpu/window-delivery-v136/record.py'
    spec = importlib.util.spec_from_file_location('xml136_receiver', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator'] == binding(reader_path)
    for row in capture['files']: assert binding(row['path']) == row
    runs = []
    for run_id in ('1697925', '1770786'):
        expected = reader.expected_identity(delivery, run_id)
        raw_summary = (RAW/f'v136-{run_id}-summary.json').read_bytes()
        summary = reader.summary(raw_summary, expected)
        operations = reader.trace((RAW/f'v136-{run_id}-trace.jsonl').read_bytes(), expected)
        assert summary['code'] == 92 and summary['javaXml']['code'] == 92
        assert summary['javaXml']['result'] == 0 and summary['javaXml']['exceptionType'] == 'java.lang.NoClassDefFoundError'
        assert all(summary['javaXml'][k] for k in ('invoked','returned','localFramePushed','localFramePopped'))
        assert summary['minecraftLibraries']['result'] == 255 and summary['minecraftLibraries']['checks'] == 41
        assert summary['minecraftSupport']['result'] == 63 and summary['minecraftSupport']['checks'] == 35
        assert summary['nioFilesystem']['mask'] == 7 and summary['nioFilesystem']['code'] == 0
        assert [summary['nioFilesystem'][k] for k in ('directoryChecks','streamChecks','cryptoChecks')] == [7,20,8]
        assert (RAW/f'v136-{run_id}-fault.json').read_bytes() == b''
        assert operations[-1] == dict(operation='shell-exit-request', stage=6, code=92)
        # Keep all typed, identity-checked data. Never clear code92 or replace
        # the failed XML result to turn this into a synthetic success record.
        rejected = False
        try: reader.validate_success(summary, operations)
        except ValueError as error: rejected = True; reason = str(error)
        assert rejected
        diagnostic = capture['perRunDiagnostics'][run_id]
        text = Path(diagnostic['path']).read_text()
        cause = "'void java.net.InetAddress.init()'"
        final = 'Could not initialize class java.net.InetAddress'
        assert 'java/lang/UnsatisfiedLinkError' in text and cause in text and final in text
        first = text.index(cause); last = text.rindex(final)
        assert first < last and 'XmlRuntimeProbe' in text[last:]
        runs.append(dict(runId=run_id, summary=summary, fullSuccessRejected=True,
                         rejection=reason, perRunDiagnostic=diagnostic,
                         firstNativeFailure='java.lang.UnsatisfiedLinkError: void java.net.InetAddress.init()',
                         xmlFailure='java.lang.NoClassDefFoundError: Could not initialize class java.net.InetAddress'))
    report = dict(schema=1, status='partial_existing_workload_passes_xml_fails_missing_address_native',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.36',
        buildId=delivery['buildId'], packageSha256=delivery['package']['sha256'],
        delivery=binding(delivery_path), rawCapture=binding(RAW/'capture-report.json'),
        rawRecords=capture['files'], runs=runs, cleanExitUserConfirmed=True,
        libraryAssertionsPassedInBothRuns=76, nioAssertionsPassedInBothRuns=35,
        xmlReturnedSuccess=False, fullSuccess=False, loggingStabilityEstablished=False,
        consoleTested=True, nativePlay=False, actualMinecraftStartupTested=False,
        inputs=[binding(__file__),binding(reader_path)],
        scope='Two identity-checked partial runs. Existing library/NIO checks return their expected results; XML invocation and cleanup occur but XML throws due the earlier missing InetAddress.init native. Full success validator rejects unchanged records. User confirms return home. No complete XML, networking, gameplay, stability or performance claim.')
    target.write_text(json.dumps(report, indent=2)+'\n')
    progress.write_text(json.dumps(dict(schema=1, status=report['status'],
        consoleEvidence=binding(target), nativePlay=False, fullSuccess=False,
        next='Port and regression-test the missing InetAddress native initialization/address operations; preserve the XML fixture unchanged.'),indent=2)+'\n')
    print(json.dumps(dict(report=str(target), status=report['status'])))

if __name__ == '__main__': main()
