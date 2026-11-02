"""Preserve Mesa's initialized/zero TLS sections in a page-aligned Orbis layout."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sdk-script', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
data = args.sdk_script.read_bytes()
expected = 'e52b4bf39ecf6db66c861d130fe89a67aec6e34c5af394faf60331a1655769c1'
if hashlib.sha256(data).hexdigest() != expected:
    raise ValueError('Expected the pinned OpenOrbis 0.5.4 link.x before TLS layout adaptation')
source = data.decode('utf-8').replace('\r\n', '\n')
old = '\t.tls : {\n\t\t*(.tdata);\n\t\t*(.tbss);\n\t}'
new = '''    /* Section-split Mesa TLS must retain initialized versus zero-fill data. */
    . = ALIGN(0x4000);
    /* OpenOrbis writes PT_TLS alignment 32 into OELF. Match the compiler's
       TLS block rounding while keeping its mapped virtual address page aligned. */
    .tdata : ALIGN(32) { *(.tdata .tdata.*) }
    .tbss : ALIGN(8) { *(.tbss .tbss.*) }'''
if source.count(old) != 1:
    raise ValueError('Unexpected SDK TLS section anchor')
patched = source.replace(old, new).encode('utf-8')
args.output.write_bytes(patched)
receipt = {'schema': 1, 'sdkScript': str(args.sdk_script.resolve()), 'sdkSha256': expected,
           'output': str(args.output.resolve()), 'sha256': hashlib.sha256(patched).hexdigest(),
           'scope': 'Link section layout only; no ELF/SELF fields modified after linking'}
args.output.with_suffix('.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print(json.dumps(receipt))
