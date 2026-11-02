"""Derive an explicitly console-pending progress record from verified delivery."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/launcher-progress-inet-1.37-delivered.json';assert not target.exists()
    inputs=[]
    def read(name):p=ROOT/'artifacts'/name;inputs.append(binding(p));return json.loads(p.read_text())
    d=read('gpu-window-delivery-1.37.json');p=read('gpu-java-package-1.37.json');s=read('gpu-java-window-build-1.37.json');r=read('inet-address-reference-v1.json')
    link=read('gpu-stb-session-link-reference-1.37-v3.json');schema=read('gpu-window-schema-reference-1.37.json')
    failed=read('gpu-window-console-1.36-partial.json');rejection=read('gpu-window-console-1.36-formal-rejection.json')
    assert d['transferVerified'] and d['appVersion']=='1.37' and d['package']==p['package']
    assert d['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.37.json')
    assert d['buildId']==p['buildId']==s['buildId'] and s['staticBindings']==4378
    assert p['sourceExecutable']==link['sourceExecutable']==s['executable']
    assert link['actualJniMappingsVerified']==4378 and link['actualJniPointerRelocationsVerified']==8756 and schema['checks']==887
    assert r['checks']==41 and r['missingInitRegressionReproduced'] and r['unchangedXmlFixturePassed']
    assert len(r['cases'])==7 and not r['consoleTested'] and not p['consoleTested']
    assert not failed['fullSuccess'] and rejection['reason']=='XML did not complete'
    result=dict(schema=1,status='address_native_fix_reference_checked_uploaded_console_pending',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.37',buildId=d['buildId'],
        delivery=binding(ROOT/'artifacts/gpu-window-delivery-1.37.json'),package=d['package'],remotePackage=d['remotePackage'],
        transferVerified=True,referenceCases=7,directAddressDriverAssertions=41,
        unchangedLibraryAssertionsInAddressHostReference=76,unchangedXmlAssertionsInAddressHostReference=16,
        actualJniMappings=4378,actualJniPointerRelocations=8756,negativeSchemaCases=887,
        oldFailedRunsPreserved=[x['runId'] for x in failed['runs']],
        consoleTested=False,xmlVerifiedOnPs4=False,dnsVerifiedOnPs4=False,
        loggingStabilityEstablished=False,actualMinecraftStartupTested=False,nativePlay=False,
        sourceProvenanceStatus=p['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,
        inputs=[binding(__file__),*inputs],
        next='One manual1.37 launch, then capture.py and the exact current receiver using actual run/exit evidence. No physical keyboard/mouse exercise or remote console control.',
        remaining=['Verify address/XML integration on PS4 and preserve any new failure',
            'Reliable Java network transports/DNS/TLS and secure entropy',
            'Authenticated official installation and native launcher integration',
            'Actual game startup/world/save/reload/Fabric','JIT and measured performance',
            'Complete source provenance, license resolution and public component release packaging'],
        scope='Full-file FTP readback establishes delivery of the exact checked private probe. Host source/JNI regression and actual compiled ELF checks establish a candidate fix, not a successful console XML/network/game result. VM, image and Java fixtures are preserved; no verification bypass or modified Log4j test is used.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
