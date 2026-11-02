"""Derive a console-pending capability report from full package FTP readback."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/launcher-progress-xml-1.36-delivered.json';assert not target.exists()
    path=ROOT/'artifacts/gpu-window-delivery-1.36.json';d=json.loads(path.read_text())
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified'] and d['appVersion']=='1.36' and d['remotePackage']=='/data/pkg/PS4-Java-GPU-Probe-1.36.pkg'
    for k in ('package','packageReadback','preservedPackage'):
        row=d[k];assert binding(row['path'])=={name:row[name] for name in ('path','bytes','sha256')}
        assert row['sha256']==d['package']['sha256'] and row['bytes']==d['package']['bytes']
    assert d['packageReadback']['remote']==d['remotePackage'] and binding(d['preservationIndex']['path'])==d['preservationIndex']
    references={n:binding(ROOT/'artifacts'/n) for n in ('gpu-window-console-1.35-mixed-results.json','java-xml-image-v1.json','hotspot-xml-vm-v1.json','xml-java-session-reference-v1.json','xml-combined-reference-v1.json','gpu-window-schema-reference-1.36.json','gpu-stb-session-link-reference-1.36-v3.json')}
    schema=json.loads((ROOT/'artifacts/gpu-window-schema-reference-1.36.json').read_text());assert schema['checks']==887 and schema['xmlNegativeChecks']==50
    report=dict(schema=1,status='native_ps4_xml_candidate_uploaded_console_result_pending',target=dict(console='base PS4',firmware='11.00',minecraft='1.20.1',java='17 Zero',loader='Fabric'),delivery=binding(path),package=d['package'],remotePackage=d['remotePackage'],buildId=d['buildId'],source=binding(__file__),references=references,
        previousConsoleResult='GPU1.35 one accepted full pass plus preserved earlier logging failure;NIO35 passes both',newSourceXmlClasses=2221,restrictedJavaBeansEventClasses=2,fullJavaDesktopImplemented=False,hostCombinedChecks=127,hostHeapBytes=33554432,hostJniSessionCases=4,negativeReceiverChecks=887,newExpectedConsoleXmlChecks=16,consoleTested=False,loggingStabilityEstablished=False,nativePlay=False,secureEntropyVerified=False,tlsVerified=False,actualMinecraftStartupVerified=False,worldSaveReloadVerified=False,fabricSessionVerified=False,jitVerified=False,gameplayPerformanceVerified=False,
        next='User installs/launches1.36 manually once with connected devices; no typing/clicking exercise. Capture stable project logs, then run the full formal collector. No remote control.',
        scope='Source-built XML/two JavaBeans event types and exact VM size gate are compiled/strict-linked, package/frozen source/readback verified. Console XML execution and logging stability remain pending; no full desktop API, game or performance claim.')
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
