"""Record the uploaded investigation candidate without promoting PS4 success."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/launcher-progress-nio-1.35-delivered.json';assert not target.exists()
    delivery_path=ROOT/'artifacts/gpu-window-delivery-1.35.json';d=json.loads(delivery_path.read_text())
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified']
    assert d['appVersion']=='1.35' and d['remotePackage']=='/data/pkg/PS4-Java-GPU-Probe-1.35.pkg'
    for key in ('package','packageReadback','preservedPackage'):
        row=d[key];assert binding(row['path'])=={name:row[name] for name in ('path','bytes','sha256')}
        assert row['sha256']==d['package']['sha256'] and row['bytes']==d['package']['bytes']
    assert binding(d['preservationIndex']['path'])==d['preservationIndex']
    assert d['packageReadback']['remote']==d['remotePackage']
    partial_path=ROOT/'artifacts/gpu-window-console-1.34-partial.json';partial=json.loads(partial_path.read_text())
    assert not partial['fullCombinedPass'] and not partial['nioFilesystemInvoked']
    refs={name:binding(ROOT/'artifacts'/name) for name in (
        'gpu-window-console-1.33-success.json','gpu-window-console-1.34-partial.json',
        'nio-provider-reference-v1.json','nio-init-log-reference-v135.json',
        'nio-real-regression-reference-v135.json','gpu-window-schema-reference-1.35.json')}
    report=dict(schema=1,status='native_ps4_nio_investigation_uploaded_console_result_pending',
        target=dict(console='base PS4',firmware='11.00',minecraft='1.20.1',loader='Fabric',java='17 Zero'),
        delivery=binding(delivery_path),package=d['package'],buildId=d['buildId'],
        remotePackage=d['remotePackage'],source=binding(__file__),references=refs,
        acceptedCombinedBaseline='GPU1.33/run2074838',latestPartialConsole='GPU1.34/run1838931',
        candidateConsoleTested=False,candidateNioFilesystemVerified=False,
        candidateFixedVectorCryptoVerified=False,rootLoggingFailureKnown=False,
        hostBsdProviderChecks=dict(java=15,native=25,kernelCallsInjected=True),
        rejectedRealRunRegressionChecks=5,negativeReceiverChecks=837,
        nativePlay=False,secureEntropyVerified=False,tlsVerified=False,
        actualMinecraftStartupVerified=False,worldSaveReloadVerified=False,fabricSessionVerified=False,
        jitVerified=False,gameplayPerformanceVerified=False,
        next='User manually installs/launches1.35 once; capture stable project logs before the formal collector. No physical input exercise or remote control.',
        scope='Upload and host references only. Investigation retains first-init errors and attempts independent NIO after EPROTO, preserving earlier failures. Not a claimed regression fix or game capability.')
    target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
