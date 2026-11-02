"""Validate, freeze, and optionally upload only GPU EGL1.09 with full readback.

No console control, remote deletion, retry, or overwrite. Package metadata and
every extraction proof are checked before the only permitted STOR.
"""
import argparse
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
REPORT=ROOT/'artifacts/gpu-egl-package-1.09.json'
REMOTE='/data/pkg/PS4-Java-GPU-Probe-1.09.pkg'
VERSION='1.09'
PROBE='native-egl-core32-v109'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base=load('gpu_frozen_staging_helpers',ROOT/'native/gpu/stage.py')
packager=load('gpu_egl_package_helpers',HERE/'package.py')
require,binding,read=base.require,base.binding,base.read


def validate(out):
    report=read(REPORT)
    require(report['schema']==1 and report['status']=='native_egl_experimental_package_structurally_validated' and
            report['appVersion']==VERSION and report['probe']==PROBE and report['titleId']=='PSJV00003' and
            report['contentId']=='IV0000-PSJV00003_00-PS4JAVAGPU000000' and report['faultRecordAppVersion']=='1.07',
            'Unexpected EGL package identity/status')
    require(all(report[k] is False for k in ('consoleTested','gpuAccelerated','videoOutPresented','openGL32Verified',
            'openGLConformanceEstablished','javaIntegrated','nativePlay','softwareFallbackAllowed','sourceElfRebuiltOrPatched',
            'driverArchivesRebuiltOrPatched','reproducibleSourceBuildEstablished')),
            'Static package report exceeds its scope')
    require(report['sourceProvenanceStatus']=='partial_historical_builder_divergence', 'Unrecorded provenance change')
    differences=report['historicalInputDivergences']
    require(len(differences)==1 and Path(differences[0]['historicalBinding']['path']).resolve()==ROOT/'native/gpu/build.py' and
            differences[0]['historicalBinding']['sha256']=='bdd7bdaf9332971071897a11dcc9cc8951e75eb331ed918a959d2573803c08df' and
            differences[0]['currentBinding']['sha256']=='148a852452acafcc072b0f468d1a0001867e449ac79230d283c4588d4b6ccfdb',
            'Historical recipe divergence changed')
    rows={}
    def verify(row):
        require(type(row) is dict and type(row.get('bytes')) is int and row['bytes']>=0 and
                type(row.get('sha256')) is str and re.fullmatch('[a-f0-9]{64}',row['sha256']), 'Malformed file binding')
        path=Path(row['path']).resolve()
        require(binding(path)==row, 'Changed EGL package input: '+str(path))
        require(path not in rows or rows[path]==row, 'Conflicting input binding')
        rows[path]=row
    require(len(report['inputs'])==len({r['path'] for r in report['inputs']}) and len(report['inputs'])>300,
            'Duplicate/missing recorded inputs')
    for row in report['inputs']:verify(row)
    for key in ('package','sourceExecutable','convertedOelf','eboot','privateValidator','gp4','embeddedMetadata',
                'embeddedBuildManifest','gpuBuildReport','gpuLinkReport','gpuSourceFetchReport','traceIdentityHeader'):
        verify(report[key])
    for command in report['commands']:
        require(command['exitCode']==0, 'Package command did not pass')
        verify(command['log'])
    for path in (REPORT,Path(__file__),HERE/'package.py',ROOT/'native/gpu/stage.py',ROOT/'native/gpu/v107/package.py'):
        verify(binding(path))
    validator={'__name__':'gpu_egl_structural_readonly'}
    exec(compile(Path(report['privateValidator']['path']).read_text(),report['privateValidator']['path'],'exec'),validator)
    original=object.__new__(packager.PackageBuild)
    original.elf=Path(report['sourceExecutable']['path'])
    original.validator=validator
    require(original.audit_lifecycle()==report['lifecycle'], 'Changed lifecycle proof')
    elf,oelf,eboot=[Path(report[k]['path']) for k in ('sourceExecutable','convertedOelf','eboot')]
    auth=bytes.fromhex((ROOT/'native/ps4/self-authinfo.hex').read_text().strip())
    require(validator['validate_oelf'](oelf)==report['oelfStructure'] and
            validator['validate_tls_layout'](elf,oelf)==report['tls'] and
            validator['validate_self'](eboot,oelf,True,auth)==report['selfStructure'], 'Changed SELF/OELF/TLS proof')
    imports=report['convertedImportAudit']
    require(imports['status']=='passed' and imports['strongImportCount']==report['originalImportAudit']['dynamicUndefinedCount']-1 and
            imports['optionalWeakImportCount']==1 and imports['independentNidHashesMatched']==report['originalImportAudit']['dynamicUndefinedCount'] and
            imports['allStrongAndOptionalWeakHavePublicSdkProvider'] is True and
            imports['symbolBindingAndAllImportRelocationsPreserved'] is True and
            imports['hardwareLoaderResolutionOrWeakNullBehaviorVerified'] is False, 'Import proof changed')
    link=read(report['gpuLinkReport']['path'])
    require(link['status']=='strict_linked_native_egl_core32_probe' and link['buildId']==report['buildId'] and
            link['appVersion']==VERSION and link['probe']==PROBE and link['driverArchive']==report['driverArchive'] and
            link['eglArchives']==report['eglArchives'] and link['eglArchiveSetSha256']==report['eglArchiveSetSha256'] and
            link['probeExecutable']==report['sourceExecutable'], 'Strict link/package binding mismatch')
    stage=Path(report['outputDirectory'])/'package'
    metadata,entries=validator['package_metadata'](Path(report['package']['path']),report['contentId'],report['stagedSfo'],
                                                   (stage/'sce_sys/icon0.png').read_bytes())
    require(metadata==report['packageValidation']['packageMetadata'] and report['packageValidation']['status']=='passed',
            'Package metadata proof mismatch')
    extracted=Path(report['packageValidation']['extractedDirectory'])
    if (extracted/'uroot').is_dir():extracted=extracted/'uroot'
    targets=set();byte_matches=sfo_matches=0
    for item in report['packageValidation']['files']:
        target=item['target']
        require(type(target) is str and target not in targets and not target.startswith('/') and '\\' not in target and
                all(part not in ('','.','..') for part in target.split('/')), 'Unsafe/duplicate payload path')
        targets.add(target)
        verify(item['staged'])
        require(Path(item['staged']['path']).resolve()==(stage/target).resolve(), 'Wrong staged payload location')
        actual=extracted/target
        data=actual.read_bytes() if actual.is_file() else entries.get({'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}.get(target))
        require(type(data) is bytes, 'Missing extracted payload')
        if target=='sce_sys/param.sfo':
            fields=validator['parse_sfo'](data)
            require(all(fields.get(k)==v for k,v in report['stagedSfo'].items()), 'SFO identity changed')
            sfo_matches+=1
        else:
            require(len(data)==item['staged']['bytes'] and hashlib.sha256(data).hexdigest()==item['staged']['sha256'],
                    'Extracted payload bytes changed: '+target)
            byte_matches+=1
        if actual.is_file():verify(binding(actual))
    gp4=[f.get('targ_path') for f in ET.parse(stage/'gpu-probe.gp4').getroot().findall('./files/file')]
    require(len(gp4)==len(targets)==report['packageValidation']['fileCount'] and set(gp4)==targets and
            byte_matches==len(targets)-1 and sfo_matches==1, 'Payload inventory/proof mismatch')
    embedded=read(report['embeddedMetadata']['path'])
    expected={'appVersion':VERSION,'probe':PROBE,'buildId':report['buildId'],'faultRecordAppVersion':'1.07',
              'eglArchiveSetSha256':report['eglArchiveSetSha256'],'traceFilename':'v109-N-trace.jsonl',
              'resultFilename':'v109-N-summary.json','faultFilename':'v109-N-fault.json','driverLogFilename':'v109-N-driver.log',
              'traceHeaderSchema':1,'returnedRecordStatus':'native_egl_worker_returned','nativePlatform':'EGL_PLATFORM_ORBIS_MESA',
              'pbufferSize':[640,360],'framebufferSize':[640,360],'openGLConformanceEstablished':False,'javaIntegrated':False}
    require(all(embedded.get(k)==v for k,v in expected.items()), 'Embedded EGL identity mismatch')
    proof={'schema':1,'status':'passed_native_egl_package_validation','appVersion':VERSION,'buildId':report['buildId'],
        'package':report['package'],'packageReport':binding(REPORT),'validator':binding(__file__),
        'packageInputsVerified':len(report['inputs']),'payloadFilesVerified':len(targets),
        'payloadByteMatches':byte_matches,'payloadSfoFieldMatches':sfo_matches,'selfOelfTlsLifecycleVerified':True,
        'sourceProvenanceStatus':report['sourceProvenanceStatus'],'reproducibleSourceBuildEstablished':False,
        'consoleTested':False,'gpuAccelerated':False,'openGL32Verified':False,'openGLConformanceEstablished':False,'nativePlay':False}
    path=out/'stage-validation.json';path.write_text(json.dumps(proof,indent=2)+'\n')
    verify(binding(path))
    return report,proof,rows


def schema_gate(path,rows):
    schema=read(path)
    require(schema['status']=='passed_negative_only_native_egl_receipt_schema' and type(schema['checks']) is int and
            schema['checks']>=50 and all(schema[k] is False for k in ('consoleTested','hardwarePositiveAccepted','realFtpUsed')),
            'Missing receiver/schema proof or excessive claims')
    require(schema['validator']==binding(HERE/'record.py'), 'Changed receiver/schema binding')
    for row in [binding(path),schema['validator'],*schema['inputs']]:
        require(binding(row['path'])==row, 'Changed receiver/schema input')
        rows[Path(row['path']).resolve()]=row
    retention_path=ROOT/'artifacts/gpu-egl-entrypoint-retention-reference-1.09.json'
    retention=read(retention_path)
    require(retention['status']=='passed_native_dispatch_retention_static_comparison' and
            retention['retainedActualNativeEntrypoints']==602 and retention['console1_09Tested'] is False and
            retention['crashCauseHardwareConfirmed'] is False, 'Missing native retention comparison')
    for row in [binding(retention_path),*[r['linkReport'] for r in retention['versions']],*[r['sourceExecutable'] for r in retention['versions']]]:
        require(binding(row['path'])==row, 'Changed native retention comparison input')
        rows[Path(row['path']).resolve()]=row
    return schema


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--validate-only',action='store_true')
    mode.add_argument('--prepare-only',action='store_true')
    mode.add_argument('--upload',action='store_true')
    parser.add_argument('--host',default='192.168.1.18')
    parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--schema-reference',type=Path,default=ROOT/'artifacts/gpu-egl-schema-reference-1.09.json')
    args=parser.parse_args()
    out=Path('D:/PS4-Java-Builds/gpu-egl-delivery-1.09')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    report,proof,rows=validate(out)
    schema=schema_gate(args.schema_reference,rows)
    proof.update(schemaReference=binding(args.schema_reference),receiptSchemaChecks=schema['checks'])
    path=out/'stage-validation.json';path.write_text(json.dumps(proof,indent=2)+'\n');rows[path.resolve()]=binding(path)
    if not args.prepare_only and not args.upload:
        target=ROOT/'artifacts/gpu-egl-stage-reference-1.09.json';target.write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps({'status':proof['status'],'report':str(target)}));return
    base.PACKAGE_SHA=report['package']['sha256'];base.PACKAGE_BYTES=report['package']['bytes']
    base.REPORT_SHA=binding(REPORT)['sha256'];base.REMOTE=REMOTE
    base.RECORD_NAME=re.compile(r'v109-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json|driver\.log)')
    base.MAX_RECORD_BYTES=2*1024*1024
    index,index_path=base.freeze(out,report,rows)
    source=Path(next(r['preservedPath'] for r in index['files'] if r['originalPath']==report['package']['path']))
    receipt={'schema':1,'status':'native_egl_frozen_pending_upload','createdAtUtc':base.utc(),
        'titleId':report['titleId'],'contentId':report['contentId'],'appVersion':VERSION,'probe':PROBE,'buildId':report['buildId'],
        'driverArchive':report['driverArchive'],'eglArchives':report['eglArchives'],'eglArchiveSetSha256':report['eglArchiveSetSha256'],
        'faultRecordAppVersion':'1.07','package':report['package'],'packageReport':binding(REPORT),'preservedPackage':binding(source),
        'preservationIndex':binding(index_path),'stageValidation':proof,'remotePackage':REMOTE,'endpoint':args.host+':'+str(args.port),
        'schemaReference':binding(args.schema_reference),'sourceProvenanceStatus':report['sourceProvenanceStatus'],
        'reproducibleSourceBuildEstablished':False,'uploadStarted':False,'transferVerified':False,
        'consoleTested':False,'gpuAccelerated':False,'openGL32Verified':False,'openGLConformanceEstablished':False,
        'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False,
        'remoteOverwriteGuard':'Successful listing and absent SIZE before STOR; FTP offers no atomic exclusive-create guarantee',
        'associationLimit':'Exact new build/run/archive identities plus frozen package full readback; installed executable, firmware and record origin remain unattested.'}
    target=ROOT/'artifacts/gpu-egl-delivery-1.09.json'
    if args.upload:
        require(not target.exists(), 'Existing EGL delivery receipt; refusing retry or overwrite')
        try:
            with FTP(timeout=20) as ftp:
                ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I')
                base.upload(ftp,source,out,receipt,index,index_path,time.monotonic()+900)
            receipt['status']='uploaded_native_egl_probe_frozen_and_readback_verified'
        except (OSError,ValueError,error_perm) as error:
            receipt.update(status='native_egl_upload_or_readback_failed',error=str(error),preservationIndex=binding(index_path))
            (out/'delivery-report.json').write_text(json.dumps(receipt,indent=2)+'\n');raise
        target.write_text(json.dumps(receipt,indent=2)+'\n')
    local=out/'delivery-report.json';local.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'report':str(target if args.upload else local),
                      'packageSha256':report['package']['sha256'],'packageBytes':report['package']['bytes']}))


if __name__=='__main__':
    main()
