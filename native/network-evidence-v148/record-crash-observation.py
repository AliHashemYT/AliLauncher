"""Bind incomplete real DNS traces without inventing missing group results."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, importlib.util, json, re
ROOT = Path(__file__).resolve().parents[2]


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, required=True)
    args = parser.parse_args()
    target = ROOT / 'artifacts/network-prerequisites-1.48-crash-observation.json'
    assert not target.exists()
    capture = json.loads(args.capture.read_text())
    delivery_path = ROOT / 'artifacts/gpu-window-delivery-1.48.json'
    delivery = json.loads(delivery_path.read_text())
    assert capture['delivery'] == binding(delivery_path) and delivery['appVersion'] == '1.48'
    reader_path = ROOT / 'native/gpu/window-delivery-v148/record.py'
    spec = importlib.util.spec_from_file_location('actual148_incomplete_trace', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    files = {}
    for row in capture['files']:
        assert binding(row['path']) == row
        files[Path(row['path']).name] = row
    rows = []
    for name, row in sorted(files.items()):
        match = re.fullmatch(r'v148-([0-9]{1,20})-trace\.jsonl', name)
        if not match:
            continue
        run = match[1]
        operations = reader.trace(Path(row['path']).read_bytes(), reader.expected_identity(delivery, run))
        stages = [item['javaStage'] for item in operations if 'javaStage' in item]
        assert stages[-1] == 'Java DNS invoke'
        assert stages[-4:] == ['Java NETWORK prerequisites begin', 'Native OS random device begin', 'Native OS random device returned', 'Java DNS invoke']
        assert stages.count('Minecraft entry required options verified') == 1
        assert 'Java DNS returned' not in stages and 'Zero DestroyJavaVM begin' not in stages
        assert 'v148-' + run + '-summary.json' not in files
        fault = files['v148-' + run + '-fault.json']
        assert Path(fault['path']).read_bytes() == b''
        rows.append(dict(runId=run, trace=row, fault=fault, lastTraceRecord=operations[-1],
                         entryRequiredOptionsMarkerObserved=True, nativeRandomDeviceCallReturned=True,
                         nativeRandomDeviceResultKnown=False, dnsReturned=False, nativePrngAttempted=False,
                         summaryPresent=False, vmDestroyObserved=False, fullCombinedSuccess=False))
    assert len(rows) == 3
    value = dict(schema=1, status='actual_incomplete_runs_stop_after_java_dns_invoke',
                 recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.48',
                 buildId=delivery['buildId'], packageSha256=delivery['package']['sha256'],
                 delivery=binding(delivery_path), capture=binding(args.capture), runs=rows,
                 rawRecords=capture['files'], userReportedCrash=True, summaryResultsAvailable=False,
                 dnsVerified=False, randomSourceVerified=False, secureEntropyVerified=False,
                 tlsVerifiedOnPs4=False, nativePlay=False,
                 previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.47-success.json'),
                 inputs=[binding(__file__), binding(reader_path)],
                 scope='Three stable exact-build native traces stop after the DNS invocation marker with no summary or VM-destroy marker. The native random call returned, but its status was not persisted; no random-source success is inferred. Empty pre-JVM fault files do not establish absence of a JVM-phase fault. This records location, not the crash instruction or root cause. Firmware/installed bytes and diagnostic origin remain unattested.')
    target.write_text(json.dumps(value, indent=2)+'\n')
    print(json.dumps(dict(status=value['status'], report=str(target), runIds=[row['runId'] for row in rows])))


if __name__ == '__main__':
    main()
