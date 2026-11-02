"""Derive new success records from the real, unchanged full1.37 receipt."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
RECEIPT=Path('D:/PS4-Java-Builds/gpu-window-console-1.37/run-20261019T033019884461Z/console-receipt.json')

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/gpu-window-console-1.37-success.json'
    progress=ROOT/'artifacts/launcher-progress-inet-1.37-success.json'
    assert not target.exists() and not progress.exists()
    receipt=json.loads(RECEIPT.read_text())
    assert receipt['status']=='passed_java_gpu_window_correctness' and receipt['appVersion']=='1.37' and receipt['runId']=='2013879'
    assert receipt['cleanExitUserConfirmed'] and not receipt['userReportedCrash']
    dpath=ROOT/'artifacts/gpu-window-delivery-1.37.json';delivery=json.loads(dpath.read_text())
    assert receipt['delivery']==binding(dpath) and delivery['transferVerified']
    assert receipt['buildId']==delivery['buildId'] and receipt['packageSha256']==delivery['package']['sha256']
    module=ROOT/'native/gpu/window-delivery-v137/record.py'
    spec=importlib.util.spec_from_file_location('actual137_reader',module);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
    assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator']==binding(module)
    files={}
    for row in receipt['files']:
        assert binding(row['path'])==row
        files[Path(row['path']).name]=Path(row['path']).read_bytes()
    expected=reader.expected_identity(delivery,receipt['runId'])
    operations=reader.trace(files['v137-2013879-trace.jsonl'],expected)
    summary=reader.summary(files['v137-2013879-summary.json'],expected)
    assert summary==receipt['summary'] and files['v137-2013879-fault.json']==b''
    reader.identity(reader.strict_json(files['v137-2013879-driver.log'].splitlines()[0]),expected)
    reader.validate_success(summary,operations)
    assert summary['minecraftLibraries']['checks']+summary['minecraftSupport']['checks']==76
    assert [summary['nioFilesystem'][k] for k in ('directoryChecks','streamChecks','cryptoChecks')]==[7,20,8]
    assert summary['javaXml']==dict(code=0,result=16,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    assert receipt['lastTraceRecord']==operations[-1]==dict(operation='shell-exit-request',stage=6,code=0)
    packagepath=Path(delivery['packageReport']['path']);assert binding(packagepath)==delivery['packageReport'];package=json.loads(packagepath.read_text())
    assert binding(package['sessionReport']['path'])==package['sessionReport']
    if receipt['classLoadDiagnostic']:assert binding(receipt['classLoadDiagnostic']['path'])==receipt['classLoadDiagnostic']
    prior=ROOT/'artifacts/gpu-window-console-1.36-partial.json';failure=json.loads(prior.read_text());assert not failure['fullSuccess']
    source=ROOT/'artifacts/inet-address-build-v1.json';native=json.loads(source.read_text());assert native['bindingCount']==7
    report=dict(schema=1,status='passed_native_address_xml_and_preserved_combined_session',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.37',runId=receipt['runId'],buildId=receipt['buildId'],packageSha256=receipt['packageSha256'],consoleReceipt=binding(RECEIPT),
        delivery=binding(dpath),packageBuild=binding(packagepath),nativeBuild=package['sessionReport'],addressNativeBuild=binding(source),
        rawRecords=receipt['files'],previousPartial=binding(prior),previousFormalRejection=binding(ROOT/'artifacts/gpu-window-console-1.36-formal-rejection.json'),
        preservedFailedRuns=[r['runId'] for r in failure['runs']],summary=summary,combinedLibraryAssertions=76,nioAssertions=35,xmlAssertions=16,
        selectedCombinedAssertions=127,javaManagementChecks=19,xmlVerifiedOnPs4=True,loggingConfigurationVerifiedInThisRun=True,
        loggingStabilityEstablished=False,dnsLookupVerifiedOnPs4=False,networkTransportVerified=False,secureEntropyVerified=False,
        cleanExitUserConfirmed=True,audibleToneConfirmed=False,consoleTested=True,nativePlay=False,actualMinecraftStartupTested=False,
        sourceProvenanceStatus=package['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,publicBinaryRedistributionReady=False,
        inputs=[binding(__file__),binding(module),binding(Path(delivery['schemaReference']['path']))],
        scope='Actual package/build/run-associated console bytes satisfy every unchanged receiver gate including XML16, old libraries76, NIO35, management19, real GPU/font/input/PCM and joined worker/JVM destruction. The real InetAddress initializer repair permits the unchanged XML/Log4j fixture to complete. One passing run does not establish repeat-run stability, DNS resolution, sockets/TLS, entropy, game startup, JIT or performance. Old failures remain unchanged.')
    target.write_text(json.dumps(report,indent=2)+'\n')
    value=dict(schema=1,status='address_initializer_xml_and_combined_native_session_verified_on_ps4',appVersion='1.37',runId=receipt['runId'],buildId=receipt['buildId'],
        consoleEvidence=binding(target),consoleReceipt=binding(RECEIPT),packageSha256=receipt['packageSha256'],
        libraryAssertions=76,nioAssertions=35,xmlAssertions=16,selectedCombinedAssertions=127,javaManagementChecks=19,
        javaGLResult=summary['javaGpu']['glResult'],acknowledgedFlips=summary['window']['acknowledged']+summary['javaWindow']['acknowledged']+summary['javaStb']['acknowledged'],
        workerJoined=summary['workerJoined'],vmDestroyCode=summary['javaGpu']['destroyCode'],cleanExitUserConfirmed=True,
        loggingStabilityEstablished=False,dnsLookupVerifiedOnPs4=False,nativePlay=False,actualMinecraftStartupTested=False,
        sourceProvenanceStatus=package['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,
        remaining=['Real BSD selector/pipe and TCP execution','DNS/TLS, secure entropy and remaining Java dependencies',
                   'Native launcher integration and legitimate authenticated installation','Actual Minecraft startup, world/save/reload and Fabric',
                   'JIT/performance and complete source/license/release provenance'],
        handoff=[binding(ROOT/'docs/native-gpu-stb-1.37.md'),binding(ROOT/'artifacts/target-selector-provider-inventory-v1.json')])
    progress.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],report=str(target),progress=str(progress),checks=127)))
if __name__=='__main__':main()
