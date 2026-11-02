"""Preserve both real1.35 outcomes; one accepted run is not a stability claim."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
RAW=Path('D:/PS4-Java-Builds/gpu-window-console-1.35-preflight/run-20261018T202534995809Z')
RECEIPT=Path('D:/PS4-Java-Builds/gpu-window-console-1.35/run-20261018T202946567882Z/console-receipt.json')

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/gpu-window-console-1.35-mixed-results.json'
    progress=ROOT/'artifacts/launcher-progress-nio-1.35-console.json'
    assert not target.exists() and not progress.exists()
    delivery_path=ROOT/'artifacts/gpu-window-delivery-1.35.json';delivery=json.loads(delivery_path.read_text())
    receipt=json.loads(RECEIPT.read_text());capture=json.loads((RAW/'capture-report.json').read_text())
    assert receipt['status']=='passed_java_gpu_window_correctness' and receipt['runId']=='1716250' and receipt['appVersion']=='1.35'
    assert receipt['cleanExitUserConfirmed'] and not receipt['userReportedCrash']
    assert delivery['transferVerified'] and receipt['delivery']==binding(delivery_path)
    assert receipt['buildId']==delivery['buildId'] and receipt['packageSha256']==delivery['package']['sha256']
    path=ROOT/'native/gpu/window-delivery-v135/record.py';spec=importlib.util.spec_from_file_location('gpu135_reader',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
    assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator']==binding(path)
    files={}
    for row in receipt['files']:
        assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    expected=reader.expected_identity(delivery,receipt['runId']);summary=reader.summary(files['v135-1716250-summary.json'],expected)
    operations=reader.trace(files['v135-1716250-trace.jsonl'],expected);reader.validate_success(summary,operations)
    assert summary==receipt['summary'] and files['v135-1716250-fault.json']==b''
    assert receipt['lastTraceRecord']==operations[-1]==dict(operation='shell-exit-request',stage=6,code=0)
    for row in capture['files']:assert binding(row['path'])==row
    earlier=json.loads((RAW/'v135-1672696-summary.json').read_text())
    assert earlier['buildId']==delivery['buildId'] and earlier['code']==92 and earlier['minecraftLibraries']['result']==127 and earlier['minecraftLibraries']['checks']==37
    assert earlier['minecraftLibraries']['failureTypes'][-1]=='java.lang.NoClassDefFoundError'
    reader.nio_summary(earlier['nioFilesystem'])
    assert earlier['nioFilesystem']['code']==0 and earlier['nioFilesystem']['mask']==7
    assert [earlier['nioFilesystem'][k] for k in ('directoryChecks','streamChecks','cryptoChecks')]==[7,20,8]
    # The build-level Xlog file is truncated at every VM start; it cannot be
    # assigned to the earlier failed run. The latest full run contains a missing
    # XML error caught by Netty. Preserve that fact without inventing association.
    log=next(row for row in capture['files'] if row['path'].endswith('-class-load.log'))
    text=Path(log['path']).read_text();assert 'org/xml/sax/SAXException' in text and 'XmlConfiguration' in text and 'useSlf4JLoggerFactory' in text
    report=dict(schema=1,status='nio_verified_with_one_full_pass_and_one_preserved_logging_failure',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.35',buildId=delivery['buildId'],packageSha256=receipt['packageSha256'],delivery=binding(delivery_path),consoleReceipt=binding(RECEIPT),rawCapture=binding(RAW/'capture-report.json'),rawRecords=capture['files'],
        acceptedRunId='1716250',acceptedSummary=summary,earlierFailedRunId='1672696',earlierFailedSummary=earlier,cleanExitUserConfirmed=True,
        nioChecks=35,nioPassedInBothRuns=True,combinedLibraryAssertionsInAcceptedRun=76,loggingStabilityEstablished=False,loggingRegressionRepaired=False,
        diagnostic=log,diagnosticPerRun=False,missingXmlObservedInLatestFullRun=True,missingXmlProvenCauseOfEarlierRun=False,
        consoleTested=True,nativePlay=False,actualMinecraftStartupTested=False,performanceMeasured=False,inputs=[binding(__file__),binding(path)],
        scope='Full collector accepts1716250, including original library/GPU/input/audio/shutdown gates and35 NIO/fixed-vector crypto assertions. Earlier1672696 still fails logging. Build-level Xlog has no per-run identity and is overwritten on VM startup. Missing XML is concretely observed but not proven the sole earlier-run root cause. No stability, entropy/TLS, game/world, Fabric, JIT or performance claim.')
    target.write_text(json.dumps(report,indent=2)+'\n')
    value=dict(schema=1,status='native_nio_filesystem_and_fixed_vector_crypto_verified_on_ps4_logging_stability_open',consoleEvidence=binding(target),consoleReceipt=binding(RECEIPT),appVersion='1.35',runId='1716250',buildId=delivery['buildId'],nioChecks=35,libraryChecks=76,nativePlay=False,loggingStabilityEstablished=False,
        remaining=['Resolve missing XML support and investigate logging failure across runs','Selector/TCP/DNS/TLS, trust resources and secure entropy','Authenticated official Minecraft installation and native launcher integration','Actual game startup/world/save/reload/Fabric','JIT and measured performance','Complete source provenance and public component release packaging'])
    progress.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(target),progress=str(progress))))
if __name__=='__main__':main()
