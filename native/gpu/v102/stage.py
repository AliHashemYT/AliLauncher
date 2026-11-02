"""Offline validate/freeze1.02; explicit own-path FTP upload after schema gate."""
import argparse
import ast
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT/'native/gpu/stage.py'
BASE_SHA = '850523b78d73c0525f2aa027c17a25fd8def3575e3f1daf72469a66a3ffa34ad'
REPORT = ROOT/'artifacts/gpu-trace-package-1.02.json'
REPORT_SHA = 'cd1f47a9012b1f0c255d60d05dc76f4a0c373cb61b32aa0fe0fb09d8cabbe2c4'
PACKAGE_SHA = '8169b7d026ee8275fd0c34aa0e32e5fb2b59e970e3f29ebda23ce1393aaa3554'
PACKAGE_BYTES = 151846912
REMOTE = '/data/pkg/PS4-Java-GPU-Probe-1.02.pkg'
TRACE_REFERENCE = ROOT/'artifacts/gpu-trace-reference-1.02.json'
SCHEMA_REFERENCE = ROOT/'artifacts/gpu-trace-receipt-reference-1.02.json'


def helpers():
    data = BASE.read_bytes()
    if hashlib.sha256(data).hexdigest() != BASE_SHA:
        raise ValueError('Frozen original GPU staging helpers changed')
    text = data.decode('utf-8')
    context = {'__name__': 'gpu_stage_readonly_helpers', '__file__': str(BASE)}
    exec(compile(text, str(BASE), 'exec'), context)
    context.update(REPORT=REPORT, REPORT_SHA=REPORT_SHA, PACKAGE_SHA=PACKAGE_SHA, PACKAGE_BYTES=PACKAGE_BYTES,
                   REMOTE=REMOTE, MAX_RECORD_BYTES=65536,
                   RECORD_NAME=re.compile(r'(?:run-[0-9]{1,20}\.json|v102-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json))'))
    # The immutable validator's algorithm stays unchanged. Adapt only fixed
    # version/count constants and the versioned package source used for its
    # narrow lifecycle proof; helper/FTP/freeze implementations remain intact.
    node = next(item for item in ast.parse(text).body if isinstance(item, ast.FunctionDef) and item.name == 'validate')
    class FixedVersion(ast.NodeTransformer):
        def visit_Constant(self, item):
            if type(item.value) is int and item.value in {305: 349, 108: 123, 107: 122, 140: 144, 141: 145}:
                item.value = {305: 349, 108: 123, 107: 122, 140: 144, 141: 145}[item.value]
            elif item.value == '1.00':
                item.value = '1.02'
            elif item.value == 'native/gpu/package.py':
                item.value = 'native/gpu/v102/package.py'
            return item
    module = ast.fix_missing_locations(ast.Module(body=[FixedVersion().visit(node)], type_ignores=[]))
    exec(compile(module, str(Path(__file__).resolve())+' (private1.02 validation)', 'exec'), context)
    return context


def validate(out, h):
    report, proof, rows = h['validate'](out)
    require, binding, read = [h[name] for name in ('require', 'binding', 'read')]
    def verify(row):
        actual = binding(row['path'])
        require(actual == row, 'Changed1.02 support binding: '+row['path'])
        key = Path(row['path']).resolve()
        require(key not in rows or rows[key] == row, 'Conflicting1.02 support binding')
        rows[key] = row
    verify(binding(__file__))
    verify(binding(BASE))
    reference_row = binding(TRACE_REFERENCE)
    verify(reference_row)
    reference = read(TRACE_REFERENCE)
    require(reference['status'] == 'passed_host_rejection_and_static_stack_bounds' and
            type(reference['checks']) is int and reference['checks'] == 18 and
            reference['compiledFrames']['main'] == 1048 and reference['compiledFrames']['worker'] == 88 and
            reference['compiledFrames']['ps4java_gpu_probe'] == 4024 and
            reference['requestedWorkerStackBytes'] == 8388608 and reference['newProbeStackReservationBytes'] == 4024 and
            all(reference[key] is False for key in ('runtimeWorkerStackMeasured', 'consoleTested', 'hardwareDrawVerified', 'gpuAccelerated', 'nativePlay')),
            'Missing actual18check host/static stack reference')
    for row in reference['inputs']:
        verify(row)
    verify(reference['executable'])
    link = read(report['gpuLinkReport']['path'])
    require(report['originalDriverArchivesPreserved'] is True and report['driverArchivesRebuiltOrPatched'] is False and
            report['buildId'] == link['buildId'] == '79e3145b-81e7-4a5c-9fbe-5fe05f9f0bf5' and
            report['driverArchive'] == link['driverArchive'] and
            report['requestedWorkerStackBytes'] == link['requestedWorkerStackBytes'] == 8388608,
            'Traced build/driver/worker identity mismatch')
    metadata = read(report['embeddedMetadata']['path'])
    require(metadata['appVersion'] == '1.02' and metadata['buildId'] == report['buildId'] and
            metadata['traceFilename'] == 'v102-N-trace.jsonl' and metadata['resultFilename'] == 'v102-N-summary.json' and
            metadata['traceIdentityHeader'] == report['traceIdentityHeader'] and
            metadata['driverArchiveSha256'] == report['driverArchive']['sha256'], 'Traced package metadata identity mismatch')
    proof.update(appVersion='1.02', validator=binding(__file__), readonlyHelperSource=binding(BASE),
                 traceReference=reference_row, hostStaticChecks=18, compiledFrames=reference['compiledFrames'],
                 buildId=report['buildId'], originalDriverArchivesPreserved=True,
                 inventoryRecordLimitBytes=65536, packageInputsVerified=349, payloadFilesVerified=123,
                 payloadByteMatches=122, payloadSfoFieldMatches=1)
    path = out/'stage-validation.json'
    path.write_text(json.dumps(proof, indent=2)+'\n', encoding='utf-8')
    rows[path.resolve()] = binding(path)
    return report, proof, rows


def schema_gate(path, h, rows):
    require, read, binding = [h[name] for name in ('require', 'read', 'binding')]
    require(path is not None and path.is_file(), 'Root-reviewed1.02 receiver/schema gate required before freezing/upload')
    gate = read(path)
    require(type(gate['schema']) is int and gate['schema'] == 1 and
            gate['status'] == 'passed_negative_only_gpu_v102_schema' and
            type(gate['checks']) is int and gate['checks'] == 70 and
            all(gate[key] is False for key in ('consoleTested', 'hardwarePositiveAccepted', 'realFtpUsed')),
            'Receiver schema gate is missing or makes hardware claims')
    receiver = ROOT/'native/gpu/v102/record.py'
    require(gate['validator'] == binding(receiver), 'Receiver/schema gate binding mismatch')
    fault_reference = ROOT/'artifacts/gpu-fault-reference-1.02.json'
    f=read(fault_reference)
    require(f['status']=='passed_fault_decoder_and_injected_native_action_reference' and f['cases']==3 and all(f[k] is False for k in ['consoleTested','realSignalDelivered','realKernelWriteUsed','gpuAccelerated','nativePlay']),'Missing fault reference')
    for row in [binding(path), gate['validator'], *gate['inputs'],binding(fault_reference),*f['inputs'],f['executable']]:
        require(binding(row['path']) == row, 'Changed receiver/schema input')
        rows[Path(row['path']).resolve()] = row
    return gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--validate-only', action='store_true')
    mode.add_argument('--prepare-only', action='store_true')
    mode.add_argument('--upload', action='store_true')
    parser.add_argument('--host', default='192.168.1.18')
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--schema-reference', type=Path, default=SCHEMA_REFERENCE)
    args = parser.parse_args()
    h = helpers()
    require, binding = h['require'], h['binding']
    out = Path('D:/PS4-Java-Builds/gpu-trace-delivery-1.02')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    report, proof, rows = validate(out, h)
    gate = schema_gate(args.schema_reference, h, rows)
    proof.update(schemaReference=binding(args.schema_reference), receiptSchemaChecks=gate['checks'],
                 receiver=gate['validator'], hardwarePositiveAccepted=False, realFtpUsed=False)
    proof_path = out/'stage-validation.json'
    proof_path.write_text(json.dumps(proof, indent=2)+'\n', encoding='utf-8')
    rows[proof_path.resolve()] = binding(proof_path)
    if not args.prepare_only and not args.upload:
        target = ROOT/'artifacts/gpu-trace-stage-reference-1.02.json'
        target.write_text(json.dumps(proof, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': 'passed_gpu_trace_stage_validation', 'packageInputsVerified': 349,
                          'payloadFilesVerified': 123, 'report': str(target)}))
        return
    index, index_path = h['freeze'](out, report, rows)
    package_copy = Path(next(row['preservedPath'] for row in index['files'] if row['originalPath'] == report['package']['path']))
    receipt = {'schema': 1, 'status': 'gpu_probe_frozen_pending_upload', 'createdAtUtc': h['utc'](),
        'titleId': 'PSJV00003', 'contentId': report['contentId'], 'appVersion': '1.02', 'buildId': report['buildId'],
        'driverArchive': report['driverArchive'], 'package': report['package'], 'packageReport': binding(REPORT),
        'preservedPackage': binding(package_copy), 'preservationIndex': binding(index_path), 'stageValidation': proof,
        'remotePackage': REMOTE, 'endpoint': args.host+':'+str(args.port), 'schemaReference': binding(args.schema_reference),
        'sourceProvenanceStatus': report['sourceProvenanceStatus'], 'reproducibleSourceBuildEstablished': False,
        'remoteOverwriteGuard': 'Successful directory listing and absent SIZE beforeSTOR; FTP has no atomic exclusive-create guarantee',
        'uploadStarted': False, 'transferVerified': False, 'consoleTested': False, 'gpuAccelerated': False,
        'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False,
        'associationLimit': 'Source buildId/runId/archive digest in exact new trace/summary plus inventories and package readback associate evidence; installed executable, firmware, and record origin are not attested.'}
    target = ROOT/'artifacts/gpu-trace-delivery-1.02.json'
    if args.upload:
        require(not target.exists(), '1.02 delivery already recorded; no retry or overwrite')
        try:
            with FTP(timeout=20) as ftp:
                ftp.connect(args.host, args.port)
                ftp.login()
                ftp.voidcmd('TYPE I')
                h['upload'](ftp, package_copy, out, receipt, index, index_path, time.monotonic()+900)
        except (OSError, ValueError, error_perm) as error:
            receipt.update(status='gpu_probe_upload_or_readback_failed', error=str(error), preservationIndex=binding(index_path))
            (out/'delivery-report.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
            raise
        target.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    local = out/'delivery-report.json'
    local.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'preservationIndex': receipt['preservationIndex'],
                      'report': str(target if args.upload else local)}))


if __name__ == '__main__':
    main()
