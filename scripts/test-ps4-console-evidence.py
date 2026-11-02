"""Regression checks for stale capability files from interrupted startup."""
import json
from pathlib import Path
from ps4_console_evidence import match_capabilities

root = Path(__file__).resolve().parents[1]
old = root / 'artifacts/console-ftp-20261006-081457-817990'
assert match_capabilities((old / 'diagnostic.log').read_text(encoding='utf-8'),
                          json.loads((old / 'capabilities.json').read_text(encoding='utf-8')))['status'] == 'unverified_legacy'
log = 'stage=main-entry diagnostic 1.06\nstage=run-id=100-7-200\n'
fresh = {'appVersion': '1.06', 'runId': '100-7-200', 'probes': {'display': {'status': 'not_run'}}}
assert match_capabilities(log, fresh)['probes']['display']['status'] == 'not_run'
assert match_capabilities(log, {**fresh, 'appVersion': '1.05'})['status'] == 'rejected_mismatch'
assert match_capabilities(log, {**fresh, 'runId': 'previous-run'})['status'] == 'rejected_mismatch'
assert match_capabilities('', fresh)['status'] == 'unverified_legacy'
print('PASS: real stale console report rejected; matching, version, run, and missing-log cases checked')
