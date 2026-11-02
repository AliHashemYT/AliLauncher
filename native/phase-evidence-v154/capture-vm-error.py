"""Read only the fixed project VM error file; do not print environment data."""
from datetime import datetime, timezone
from ftplib import FTP
from pathlib import Path
import hashlib, json, re, time
ROOT = Path(__file__).resolve().parents[2]
REMOTE = '/data/ps4java/gpu-probe'
NAME = 'hs_err_gpu1.54.log'
CAP = 8 * 1024 * 1024


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def main():
    out = Path('D:/PS4-Java-Builds/gpu-window-vm-error-1.54') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    delivery = ROOT / 'artifacts/gpu-window-delivery-1.54.json'
    identity = json.loads(delivery.read_text())
    assert identity['appVersion'] == '1.54' and identity['transferVerified']
    result = dict(schema=1, appVersion='1.54', buildId=identity['buildId'],
                  delivery=binding(delivery), source=binding(__file__), remote=REMOTE+'/'+NAME,
                  completeHardwareSuccess=False, nativePlay=False,
                  association='Fixed version-level ErrorFile may be overwritten across runs; no per-run identity attestation.')
    with FTP(timeout=10) as ftp:
        ftp.connect('192.168.1.18', 2121); ftp.login(); ftp.cwd(REMOTE); ftp.voidcmd('TYPE I')
        names = {Path(name).name for name in ftp.nlst()}
        result['parentListingSucceeded'] = True
        if NAME not in names:
            result.update(status='project_vm_error_file_absent_in_successful_listing')
        else:
            copies = []
            for _ in range(2):
                data = bytearray(); deadline = time.monotonic()+30
                def append(block):
                    assert len(data)+len(block) <= CAP and time.monotonic() < deadline
                    data.extend(block)
                ftp.retrbinary('RETR '+REMOTE+'/'+NAME, append, blocksize=16384)
                copies.append(bytes(data))
            assert copies[0] == copies[1]
            raw = out / NAME; raw.write_bytes(copies[0]); result['rawFile'] = binding(raw)
            lines = copies[0].decode('utf-8', errors='replace').splitlines()
            # Only the fatal signal/frame and bounded thread stack are shown.
            signals = [line for line in lines[:45] if re.search(r'^#\s+(?:SIG[A-Z]+|EXCEPTION_|Internal Error)', line)]
            frame = []
            for i, line in enumerate(lines[:70]):
                if 'Problematic frame:' in line:
                    frame = lines[i+1:i+3]; break
            native_stack = []
            for i, line in enumerate(lines):
                if line.startswith('Native frames:'):
                    for candidate in lines[i+1:i+32]:
                        if not candidate.strip(): break
                        native_stack.append(candidate)
                    break
            result.update(status='stable_project_vm_error_file_preserved',
                          fatalSignalLines=signals, problematicFrame=frame, nativeFrames=native_stack)
    path = out / 'capture-report.json'; path.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(status=result['status'], report=str(path),
                          fatalSignalLines=result.get('fatalSignalLines'),
                          problematicFrame=result.get('problematicFrame'), nativeFrames=result.get('nativeFrames'))))


if __name__ == '__main__':
    main()
