"""Regression checks against the actual omitted AUTHINFO in console build 1.04."""
import importlib.util
import json
from pathlib import Path
import struct
import tempfile

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ps4_artifacts', root / 'scripts/verify-ps4-artifacts.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
auth = bytes.fromhex((root / 'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip())
checks = []


def expect_rejection(path, label):
    try:
        validator.validate_self(path, executable=True, auth_info=auth)
    except ValueError as error:
        assert 'SELF AUTHINFO' in str(error), str(error)
        checks.append({'case': label, 'status': 'passed', 'rejection': str(error)})
    else:
        raise AssertionError('Validator accepted missing/corrupt AUTHINFO: ' + label)


for name in ('ps4', 'ps4-boot'):
    old = root / 'artifacts/console-build-1.04' / name / 'package/eboot.bin'
    expect_rejection(old, name + ': preserved 1.04 missing block')
    new = root / 'build' / name / 'package/eboot.bin'
    result = validator.validate_self(new, root / 'build' / name / 'diagnostic.oelf', True, auth)
    assert result['homebrew_authinfo']['status'] == 'passed'
    checks.append({'case': name + ': current production block', 'status': 'passed'})
    data = bytearray(new.read_bytes())
    header, metadata = struct.unpack_from('<HH', data, 12)
    data[header + metadata - 256 + 16] ^= 1
    with tempfile.TemporaryDirectory(prefix='ps4java-authinfo-') as directory:
        corrupt = Path(directory) / 'eboot.bin'
        corrupt.write_bytes(data)
        expect_rejection(corrupt, name + ': corrupted capability block')

report = {'schema': 1, 'status': 'passed', 'checks': checks,
          'scope': 'Actual SELF metadata regression, not console USB permission behavior'}
(root / 'artifacts/self-authinfo-regression.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('Six AUTHINFO checks passed; old missing blocks and corrupt blocks rejected.')
