"""Regress the actual Mesa TLS underallocation caught during target execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('artifact_checks', root / 'scripts/verify-ps4-artifacts.py')
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=root / 'build/ps4-mesa')
args = parser.parse_args()
elf, oelf = args.output / 'diagnostic.elf', args.output / 'diagnostic.oelf'
result = checks.validate_tls_layout(elf, oelf)
if result['status'] != 'passed' or result['initialized_bytes'] == 0:
    raise ValueError('Build the Mesa diagnostic with initialized TLS before this regression')
data = bytearray(elf.read_bytes())
header, programs = checks.parse_elf(data)
index = next(i for i, p in enumerate(programs) if p['type'] == 7)
# Reproduce the real first failing build: compiler TPOFF padding of 16 KiB,
# while create-fself emits PT_TLS alignment 32 and allocates just 64 bytes.
struct.pack_into('<Q', data, header[5] + index * header[9] + 48, 0x4000)
with tempfile.TemporaryDirectory(prefix='ps4-tls-regression-') as temporary:
    bad = Path(temporary) / 'underallocated.elf'
    bad.write_bytes(data)
    try:
        checks.validate_tls_layout(bad, oelf)
    except ValueError as error:
        if 'smaller than the compiler TLS block' not in str(error):
            raise
        rejection = str(error)
    else:
        raise ValueError('Known TLS underallocation was not rejected')
report = {'schema': 1, 'scope': 'Static TLS layout regression; no console execution',
          'status': 'passed', 'elfSha256': hashlib.sha256(elf.read_bytes()).hexdigest(),
          'oelfSha256': hashlib.sha256(oelf.read_bytes()).hexdigest(),
          'validLayout': result, 'knownBadLayoutRejected': rejection}
destination = root / 'artifacts/ps4-tls-layout-regression.json'
destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'report': str(destination)}))
