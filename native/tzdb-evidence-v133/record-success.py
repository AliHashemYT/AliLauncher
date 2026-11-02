"""Derive immutable capability/handoff reports from the actual full1.33 receipt."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
RECEIPT=Path('D:/PS4-Java-Builds/gpu-window-console-1.33/run-20261018T144620195521Z/console-receipt.json')
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-window-console-1.33-success.json'
    progress=ROOT/'artifacts/launcher-progress-tzdb-1.33-success.json'
    assert not target.exists() and not progress.exists()
    receipt=json.loads(RECEIPT.read_text());assert receipt['status']=='passed_java_gpu_window_correctness'
    assert receipt['runId']=='2074838' and receipt['appVersion']=='1.33' and receipt['cleanExitUserConfirmed'] and not receipt['userReportedCrash']
    delivery_path=ROOT/'artifacts/gpu-window-delivery-1.33.json';delivery=json.loads(delivery_path.read_text())
    assert receipt['delivery']==binding(delivery_path) and delivery['transferVerified']
    assert receipt['buildId']==delivery['buildId'] and receipt['packageSha256']==delivery['package']['sha256']
    module_path=ROOT/'native/gpu/window-delivery-v133/record.py'
    spec=importlib.util.spec_from_file_location('actual_gpu133_success_reader',module_path)
    reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
    gate=json.loads(Path(delivery['schemaReference']['path']).read_text());assert gate['validator']==binding(module_path)
    files={}
    for row in receipt['files']:
        assert binding(row['path'])==row
        files[Path(row['path']).name]=Path(row['path']).read_bytes()
    expected=reader.expected_identity(delivery,receipt['runId'])
    operations=reader.trace(files['v133-2074838-trace.jsonl'],expected)
    summary=reader.summary(files['v133-2074838-summary.json'],expected)
    assert summary==receipt['summary'] and files['v133-2074838-fault.json']==b''
    reader.identity(reader.strict_json(files['v133-2074838-driver.log'].splitlines()[0]),expected)
    reader.validate_success(summary,operations)
    assert summary['minecraftLibraries']['checks']+summary['minecraftSupport']['checks']==76
    assert receipt['lastTraceRecord']==operations[-1]==dict(operation='shell-exit-request',stage=6,code=0)
    package_path=Path(delivery['packageReport']['path']);assert binding(package_path)==delivery['packageReport']
    package=json.loads(package_path.read_text());native_path=Path(package['sessionReport']['path']);assert binding(native_path)==package['sessionReport']
    if receipt['classLoadDiagnostic']:assert binding(receipt['classLoadDiagnostic']['path'])==receipt['classLoadDiagnostic']
    report=dict(schema=1,status='passed_native_support_libraries_timezone_management_gpu_input_audio_and_shutdown',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.33',runId=receipt['runId'],buildId=receipt['buildId'],packageSha256=receipt['packageSha256'],formalCollectorStatus=receipt['status'],
        consoleReceipt=binding(RECEIPT),rawRecords=receipt['files'],delivery=binding(delivery_path),packageBuild=binding(package_path),nativeBuild=binding(native_path),
        previousCombinedBaseline=binding(ROOT/'artifacts/gpu-window-console-1.31-success.json'),previousPartialResult=binding(ROOT/'artifacts/gpu-window-console-1.32-partial.json'),
        timezoneBuild=binding(ROOT/'artifacts/java-tzdb-build-v1.json'),hostRepairReference=binding(ROOT/'artifacts/minecraft-support-tzdb-reference-v1.json'),
        minecraftLibraries=summary['minecraftLibraries'],minecraftSupport=summary['minecraftSupport'],javaManagement=summary['javaManagement'],summary=summary,
        totalLibraryAssertions=76,officialLibraryCount=28,timezoneRepairVerifiedOnHardware=True,cleanExitUserConfirmed=True,audibleToneConfirmed=False,
        consoleTested=True,nativePlay=False,actualMinecraftStartupTested=False,openGLConformanceEstablished=False,performanceMeasured=False,
        sourceProvenanceStatus=package['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,
        inputs=[binding(__file__),binding(module_path),binding(Path(delivery['schemaReference']['path']))],
        scope='Actual package/build/run-associated console records satisfy every original receiver success gate. Source-generated timezone resource restores all35 support assertions alongside original41, management19 and GPU/font/input/audio with clean VM destruction. No game/world/Fabric/JIT/performance/conformance, new human audibility or firmware attestation.')
    target.write_text(json.dumps(report,indent=2)+'\n')
    value=dict(schema=1,status='native_support_dependency_and_timezone_milestone_verified_on_ps4',appVersion='1.33',runId=receipt['runId'],buildId=receipt['buildId'],consoleEvidence=binding(target),
        consoleReceipt=binding(RECEIPT),packageSha256=receipt['packageSha256'],originalLibraryAssertions=41,newSupportAssertions=35,combinedAssertions=76,officialLibraries=28,
        timezoneRepairVerifiedOnHardware=True,javaManagementChecks=19,javaGLResult=summary['javaGpu']['glResult'],fontGlyphs=summary['javaStb']['glyphs'],fontChecks=summary['javaStb']['checks'],
        acknowledgedFlips=summary['window']['acknowledged']+summary['javaWindow']['acknowledged']+summary['javaStb']['acknowledged'],pcm=summary['audioPcm'],inputLifecycle=summary['gpuInput'],
        workerJoined=summary['workerJoined'],vmDestroyCode=summary['javaGpu']['destroyCode'],cleanExitUserConfirmed=True,audibleToneConfirmed=False,nativePlay=False,
        remaining=['Real Java NIO directory/file-channel operations and cleanup','Source crypto policy/trust/hostname data plus native provider and secure entropy execution','Selector/TCP/DNS/TLS and remaining platform dependencies','Native launcher services and legitimate authenticated installation','Actual Minecraft startup, world/save/reload and Fabric/controller mods','JIT/performance measurements and complete source/release readiness'],
        sourceProvenanceStatus=package['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,publicBinaryRedistributionReady=False,
        handoff=[binding(ROOT/'docs/minecraft-support-tzdb-1.33.md'),binding(ROOT/'docs/runtime-data-audit-v1.md'),binding(ROOT/'docs/nio-selector-adapter-v1.md')])
    progress.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],report=str(target),progress=str(progress),assertions=76,vmDestroy=value['vmDestroyCode'],flips=value['acknowledgedFlips'])))
if __name__=='__main__':main()
