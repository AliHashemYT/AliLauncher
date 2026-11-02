"""Accept probe results only when report identity matches the retrieved log."""
import re


def match_capabilities(log, capabilities):
    version = re.search(r'main-entry diagnostic ([0-9.]+)', log)
    run = re.search(r'^stage=run-id=([^\r\n]+)$', log, re.M)
    if not version or not run:
        return {'status': 'unverified_legacy', 'reason': 'Log has no version/run identity pair'}
    if capabilities.get('appVersion') != version[1] or capabilities.get('runId') != run[1]:
        return {'status': 'rejected_mismatch', 'reason': 'Report version/run differs from diagnostic log'}
    return {'status': 'matched', 'appVersion': version[1], 'runId': run[1],
            'probes': capabilities.get('probes', {})}
