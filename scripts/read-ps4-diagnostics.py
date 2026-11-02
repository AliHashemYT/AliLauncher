"""Read only this project's existing console logs via an enabled FTP server."""
import argparse
from datetime import datetime
from ftplib import FTP, error_perm
import hashlib
import json
from pathlib import Path
import re
from ps4_console_evidence import match_capabilities

RUN_NAME = re.compile(r'(?P<version>[0-9]+\.[0-9]+)-(?P<run>[0-9]+-[0-9]+-[0-9]+)(?:-[1-9][0-9]*)?\Z')
ROOT = Path(__file__).resolve().parents[1]


def validated_run(value):
    if len(value) > 128 or not RUN_NAME.fullmatch(value):
        raise argparse.ArgumentTypeError('Run must be an exact version/run folder name, such as 1.22-100-7-200')
    return value


def read_diagnostics(args, destination=None, ftp_factory=FTP):
    destination = destination or ROOT / 'artifacts' / ('console-ftp-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    destination = Path(destination)
    destination.mkdir(parents=True)
    run = validated_run(args.run) if args.run else None
    remote = '/data/ps4java' + ('/runs/' + run if run else '')
    report = {'schema': 1, 'endpoint': f'{args.host}:{args.port}', 'evidence': 'console-ftp-read',
              'scope': 'Read-only project diagnostic files; no remote modifications',
              'remoteDirectory': remote, 'files': []}
    if run:
        report['runHistory'] = run
    ftp = ftp_factory(timeout=10)
    log = ''
    try:
        ftp.connect(args.host, args.port)
        ftp.login()
        ftp.set_pasv(True)
        names = ('diagnostic.log', 'capabilities.json')
        if not run:
            names += ('boot-probe.log', 'mesa-probe.ppm')
        if args.jvm_errors:
            # Never combine a selected historical run with the shared latest error file.
            names += ('hs_err_zero.log',)
        for name in names:
            contents = bytearray()

            def receive(chunk):
                if len(contents) + len(chunk) > 4 * 1024 * 1024:
                    raise ValueError('Diagnostic exceeds the 4 MiB retrieval limit')
                contents.extend(chunk)

            try:
                ftp.retrbinary('RETR ' + remote + '/' + name, receive)
                (destination / name).write_bytes(contents)
                report['files'].append({'name': name, 'bytes': len(contents),
                                        'sha256': hashlib.sha256(contents).hexdigest()})
            except error_perm as error:
                report['files'].append({'name': name, 'error': str(error)})
        if (destination / 'diagnostic.log').exists():
            log = (destination / 'diagnostic.log').read_text(encoding='utf-8', errors='replace')
            version = re.search(r'main-entry diagnostic ([0-9.]+)', log)
            report['diagnosticsAppVersion'] = version[1] if version else 'unknown'
            report['usbLastResults'] = {path: int(code) for path, code in
                                       re.findall(r'^(/(?:mnt/)?usb[0-7]) (?:READY|MARKER|DIRECTORY|WRITE|SYNC): (-?\d+)$', log, re.M)}
            exports = re.findall(r'^USB export: (-?\d+)$', log, re.M)
            report['lastUsbExportCode'] = int(exports[-1]) if exports else None
        if (destination / 'capabilities.json').exists():
            capabilities = json.loads((destination / 'capabilities.json').read_text(encoding='utf-8'))
            identity = match_capabilities(log, capabilities)
            if run and identity['status'] == 'matched':
                expected = RUN_NAME.fullmatch(run)
                if identity['appVersion'] != expected['version'] or identity['runId'] != expected['run']:
                    identity = {'status': 'rejected_mismatch', 'reason': 'Report version/run differs from selected history folder'}
            report['capabilityIdentity'] = identity
            if identity['status'] == 'matched':
                report['probes'] = identity['probes']
        report['status'] = 'read_completed'
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = str(error)
    finally:
        ftp.close()
        (destination / 'ftp-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report, destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--run', type=validated_run, help='Retrieve one exact retained version/run folder instead of the shared latest files')
    parser.add_argument('--jvm-errors', action='store_true', help='Also read hs_err_zero.log from the same selected directory (bounded to 4 MiB)')
    args = parser.parse_args()
    report, destination = read_diagnostics(args)
    print(json.dumps({'status': report['status'], 'saved': str(destination),
                      'appVersion': report.get('diagnosticsAppVersion'),
                      'lastUsbExportCode': report.get('lastUsbExportCode'),
                      'capabilityIdentity': report.get('capabilityIdentity', {}).get('status'),
                      **({'error': report['error']} if 'error' in report else {})}, indent=2))
    return 1 if report['status'] == 'failed' else 0


if __name__ == '__main__':
    raise SystemExit(main())
