"""Build public test identity and target fixture; execute seven interpreted host TLS scenarios."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,traceback
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/java-tls-loopback-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-tls-loopback-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];phase='bind';value={};failed=None
    def bind(p,row=None):
        r=binding(p)
        if row:assert row==r,str(p)
        assert r['path'] not in inputs or inputs[r['path']]==r
        inputs[r['path']]=r;return r
    env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout+p.stderr
    try:
        bind(__file__)
        for name in ('GenerateTestCertificates.java','Ps4TlsChannel.java','TlsLoopbackProbe.java'):bind(HERE/name)
        imagep=ROOT/'artifacts/java-ec-image-v1.json';bind(imagep);image=json.loads(imagep.read_text())
        ecp=ROOT/'artifacts/java-ec-source-v1.json';bind(ecp);ec=json.loads(ecp.read_text());providerclasses=Path(ec['outputDirectory'])/'classes';jmods=Path(image['outputDirectory'])/'final-jmods'
        for row in image['moduleArchives'].values():bind(row['path'],row)
        for row in ec['classFiles']:bind(row['path'],row)
        exports=['--add-exports','java.base/sun.security.x509=ALL-UNNAMED','--add-exports','java.base/sun.security.util=ALL-UNNAMED']
        phase='compile-test-identity-generator';tools=out/'tools';run([JDK/'bin/javac.exe',*exports,'-d',tools,HERE/'GenerateTestCertificates.java'],'compile-public-test-generator')
        phase='generate-public-test-identities';resources={}
        for suffix in ('a','b'):
            run([JDK/'bin/java.exe',*exports,'--patch-module','jdk.crypto.ec='+str(providerclasses),'-cp',tools,'GenerateTestCertificates',out/('fixtures-'+suffix)],'generate-public-test-'+suffix)
        files={'test-root.der','unrelated-test-root.der','test-server.der','expired-test-server.der','PUBLIC-TEST-SERVER-KEY.pk8'}
        assert {p.name for p in (out/'fixtures-a').iterdir()}==files
        for name in sorted(files):
            a=bind(out/'fixtures-a'/name);b=bind(out/'fixtures-b'/name);assert (a['bytes'],a['sha256'])==(b['bytes'],b['sha256']);resources[name]=a
        phase='compile-target-fixture';classes=out/'classes'
        run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base,jdk.crypto.ec','-source','17','-target','17','-XDstringConcat=inline','-encoding','UTF-8','-d',classes,HERE/'Ps4TlsChannel.java',HERE/'TlsLoopbackProbe.java'],'compile-target-tls')
        fixture=classes/'tls-test';fixture.mkdir()
        for name in sorted(files):(fixture/name).write_bytes((out/'fixtures-a'/name).read_bytes());bind(fixture/name)
        jar=out/'ps4-tls-loopback-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-target-fixture');bind(jar)
        driver=out/'TlsSourceHostReference.java';driver.write_text('public class TlsSourceHostReference {public static void main(String[] a)throws Exception {try {int m=TlsLoopbackProbe.hostReference();if(m!=127||TlsLoopbackProbe.checks()!=53)throw new AssertionError("TLS mask/count "+m+"/"+TlsLoopbackProbe.checks());System.out.println("TLS_REFERENCE_MASK "+m+" CHECKS "+TlsLoopbackProbe.checks());}catch(Throwable t){System.err.println("TLS_REFERENCE_FAILED_MASK "+TlsLoopbackProbe.mask());t.printStackTrace();System.exit(1);}}}');bind(driver)
        run([JDK/'bin/javac.exe','-cp',jar,'-d',out/'driver',driver],'compile-host-driver')
        phase='execute-interpreted-host-tls'
        text=run([JDK/'bin/java.exe','-Xint','-Xms8m','-Xmx128m','-Djava.net.preferIPv4Stack=true','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','--patch-module','jdk.crypto.ec='+str(providerclasses),'-Xlog:class+load=info:file=tls-host-classes.log','-cp',str(out/'driver')+os.pathsep+str(jar),'TlsSourceHostReference'],'execute-seven-host-scenarios')
        assert 'TLS_REFERENCE_MASK 127 CHECKS 53' in text;clog=out/'tls-host-classes.log';bind(clog)
        assert any('sun.security.ec.SunEC source: ' in s and '/classes/' in s for s in clog.read_text().splitlines())
        value=dict(status='passed_seven_interpreted_host_tls_loopback_scenarios',imageBuild=bind(imagep),sourceEcProvider=bind(ecp),probeJar=bind(jar),tlsChannelSource=bind(HERE/'Ps4TlsChannel.java'),probeSource=bind(HERE/'TlsLoopbackProbe.java'),generatorSource=bind(HERE/'GenerateTestCertificates.java'),publicTestResources=resources,independentTestFixturesIdentical=True,deterministicPublicTestKeysOnly=True,livePrivateKeysOrTokensUsed=False,hostInterpreterOnly=True,sourceEcProviderPatched=True,targetJavaBaseExecuted=False,hostRandomAlgorithm='SUN:DRBG',targetRandomAlgorithm='SUN:NativePRNGNonBlocking',randomFallbackAllowed=False,expectedMask=127,expectedChecks=53,expectedCheckpoints=15,scenarios=['verified_tls13_http_loopback_and_mutual_close','wrong_hostname_rejected','unrelated_trust_root_rejected','expired_leaf_rejected','stalled_peer_deadline','missing_close_notify_rejected','response_size_bound'],protocol='TLSv1.3',cipherSuite='TLS_AES_128_GCM_SHA256',endpointIdentificationAlgorithm='HTTPS',trustManagerFactory='SunJSSE:PKIX',customTrustManagerInstalled=False,systemTrustStoreReadOrWritten=False,globalTrustBundleApproved=False,unapprovedTrustSourceCandidateUsed=False,connectionsRestrictedToIpv4Loopback=True,contextPerCasePreventsResumption=True,allWorkersJoinedAndSocketsClosed=True,consoleTested=False,tlsVerifiedOnPs4=False,secureEntropyVerified=False,authenticationTested=False,nativePlay=False,scope='Actual TCP-encrypted TLS1.3 request/response and six rejection/deadline/closure/bound cases through production SSLEngine channel. Source EC patched into interpreted Windows host; JSSE/java.base and I/O are host implementations. Deterministic public TEST CA/key/cert only, no live trust/auth policy or system store. Target compilation is not target execution.')
    except Exception as failure:
        failed=failure;log=out/'failed-reference.txt';log.write_text(traceback.format_exc());bind(log);value=dict(status='tls_loopback_reference_failed',failedPhase=phase,reason=type(failure).__name__,log=bind(log),consoleTested=False,tlsVerifiedOnPs4=False,nativePlay=False)
    value.update(schema=1,outputDirectory=str(out),inputs=list(inputs.values()),commands=commands)
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],report=str(target),phase=phase)))
    return 1 if failed else 0
if __name__=='__main__':raise SystemExit(main())
