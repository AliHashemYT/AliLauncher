"""Read-only native metadata package gates; no FTP or console operations."""
import ast
import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

def main():
    source = ROOT / 'scripts/stage-ps4-diagnostic.py'
    tree = ast.parse(source.read_text())
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'validate_nio_native_inputs')
    namespace = dict(Path=Path, hashlib=hashlib, json=json)
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), namespace)
    validate = namespace['validate_nio_native_inputs']
    evidence = json.loads(Path('D:/PS4-Java-Builds/diagnostics-1.29/build-evidence.json').read_text(encoding='utf-8-sig'))
    native = evidence['nioMetadataInputs']
    pc_path = Path(native['reference']['path']).resolve()
    build_path = Path(native['targetBuild']['path']).resolve()
    pc = json.loads(pc_path.read_text())
    build = json.loads(build_path.read_text())
    validate(ROOT, evidence)
    checks = 1
    for modify in (
        lambda x: x.update(appVersion='1.28'),
        lambda x: x.update(nioNativeMetadataProbe=False),
        lambda x: x['nioMetadataInputs'].update(jniExecuted=True),
        lambda x: x['nioMetadataInputs'].update(javaNioMetadataVerified=True),
        lambda x: x['nioMetadataInputs'].update(sourceSha256='0'*64),
        lambda x: x['nioMetadataInputs']['backendObject'].update(sha256='0'*64),
    ):
        altered = copy.deepcopy(evidence); modify(altered)
        try: validate(ROOT, altered)
        except ValueError: checks += 1
        else: raise AssertionError('Accepted changed package binding or scope')
    original_read = Path.read_text
    for document, path, mutations in (
        (pc, pc_path, [lambda x, k=k, v=v: x.update({k:v}) for k,v in (
            ('status','pending'), ('pinnedAttributeFieldsVerified',13),
            ('pinnedAttributeFieldsVerified',14.0), ('actualCreateCode',False),
            ('actualDestroyCode',False), ('consoleTested',True), ('targetJniExecuted',True),
            ('fileKeyIdentityHardwareVerified',True), ('injectedKernelStat',False),
            ('nativeIdentityProbeAndFormatterVerified',False),
            ('javaFileKeyEqualityVerifiedWithInjectedStat',False),
        )] + [lambda x: x['consoleProbeSource'].update(sha256='0'*64),
              lambda x: x['buildReport'].update(sha256='0'*64),
              lambda x: x['inputs'][0].update(sha256='0'*64)]),
        (build, build_path, [lambda x:x.update(status='pending'),
                            lambda x:x.update(currentDirectoryBackendAvailable=True),
                            lambda x:x.update(sourceCommit='unverified'),
                            lambda x:x['units'][0]['object'].update(sha256='0'*64)]),
    ):
        for modify in mutations:
            altered = copy.deepcopy(document); modify(altered)
            def read(instance, *args, **kwargs):
                if instance.resolve() == path: return json.dumps(altered)
                return original_read(instance, *args, **kwargs)
            with patch.object(Path, 'read_text', read):
                try: validate(ROOT, evidence)
                except ValueError: checks += 1
                else: raise AssertionError('Accepted invalid NIO reference or build')
    print(f'NIO packaging gates passed: {checks}; no console execution claimed.')

if __name__ == '__main__': main()
