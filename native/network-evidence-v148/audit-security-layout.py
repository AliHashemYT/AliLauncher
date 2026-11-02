"""Inspect actual candidate files without claiming TLS or random-source security."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def checked(row):
    assert binding(row['path']) == row
    return Path(row['path'])


def main():
    target = ROOT / 'artifacts/network-security-layout-review-v148.json'
    assert not target.exists()
    package_path = ROOT / 'artifacts/gpu-java-package-1.48.json'
    package = json.loads(package_path.read_text())
    assert package['appVersion'] == '1.48'
    session_path = checked(package['sessionReport'])
    session = json.loads(session_path.read_text())
    image_path = checked(session['runtimeImageBuild'])
    image = json.loads(image_path.read_text())
    assert image['runtimeImage'] == session['runtimeImage']
    checked(image['runtimeImage'])
    modules = sorted(image['moduleArchives'])
    assert modules == sorted(image['bootstrapModules'] + image['platformModules'])
    base_jmod = checked(image['moduleArchives']['java.base'])
    required_classes = (
        'classes/sun/security/provider/NativePRNG.class',
        'classes/sun/security/provider/NativePRNG$NonBlocking.class',
        'classes/sun/security/provider/NativePRNG$RandomIO.class',
        'classes/sun/security/ssl/SunJSSE.class',
        'classes/javax/net/ssl/HttpsURLConnection.class',
    )
    with zipfile.ZipFile(base_jmod) as archive:
        class_hashes = {}
        for name in required_classes:
            data = archive.read(name)
            class_hashes[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    security = checked(session['securityFile'])
    properties = security.read_text()
    providers = re.findall(r'^security\.provider\.(\d+)\s*=\s*(\S+)\s*$', properties, re.M)
    assert ('1', 'SUN') in providers and any(name == 'SunEC' for _, name in providers)
    upstream = ROOT / '.deps/openjdk17-bsd/src/java.base'
    source_paths = [
        upstream / 'unix/classes/sun/security/provider/NativePRNG.java',
        upstream / 'share/classes/sun/security/provider/SunEntries.java',
    ]
    native_source = source_paths[0].read_text()
    assert re.search(r'case NONBLOCKING:\s*seedFile = new File\(NAME_URANDOM\);\s*nextFile = new File\(NAME_URANDOM\);', native_source)
    packaged_trust_paths = [name for name in package['runtimePayloads']
                           if any(word in name.lower() for word in ('cacerts', 'jssecacerts', 'truststore'))]
    value = dict(
        schema=1, status='inspected_candidate_security_layout_not_tls_validation',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.48',
        buildId=package['buildId'], packageBuild=binding(package_path),
        sessionBuild=binding(session_path), imageBuild=binding(image_path),
        runtimeImage=image['runtimeImage'], javaBaseArchive=image['moduleArchives']['java.base'],
        modules=modules, selectedClassHashes=class_hashes, securityFile=binding(security),
        configuredProviders=[dict(position=int(n), name=name) for n, name in providers],
        ecProviderModuleIncluded='jdk.crypto.ec' in modules,
        packagedNamedDefaultTrustStores=packaged_trust_paths,
        sourceCommit=image['sourceCommit'], sourceReferences=[binding(p) for p in source_paths],
        unixNonblockingSourcePaths=['/dev/urandom', '/dev/urandom'],
        nativeProviderExecutionTested=False, consoleTested=False,
        secureEntropyVerified=False, tlsVerifiedOnPs4=False,
        credentialsUsed=False, nativePlay=False,
        requiredBeforeHttps=[
            'Observe actual DNS and explicit OS/Java random-source results, then review the OS entropy source.',
            'Provide and test the selected elliptic-curve crypto implementation or another deliberately supported TLS configuration.',
            'Supply source-bound trust roots and validate certificate chains, hostnames and console time.',
            'Verify bounded HTTPS exchanges and rejection of wrong-host, expired and untrusted certificates on the console.',
        ],
        inputs=[binding(__file__)],
        scope='Read-only file/class inventory and upstream path-selection review. Class presence is not provider execution or an HTTPS handshake. The provider configuration names SunEC while this image lacks jdk.crypto.ec. No named default trust-store payload was found; this is not an exhaustive absence proof for custom trust managers or external console files. No candidate bytes, accounts, console state or runtime policies changed.',
    )
    target.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], report=str(target), modules=modules,
                          ecProviderModuleIncluded=value['ecProviderModuleIncluded'],
                          packagedNamedDefaultTrustStores=packaged_trust_paths)))


if __name__ == '__main__':
    main()
