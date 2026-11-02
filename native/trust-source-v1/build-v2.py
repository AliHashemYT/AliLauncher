"""Generate reproducible source CA candidates; leave trust approval explicit."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SOURCE=ROOT/'.deps/openjdk17-bsd';JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/java-trust-source-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/java-trust-source-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];source_blob_checks=[]
    def bind(path):
        row=binding(path);assert row['path'] not in inputs or inputs[row['path']]==row;inputs[row['path']]=row;return row
    tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',str(SOURCE),'ls-tree','-r',PIN],text=True)
    blobs={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in tree.splitlines()}
    def pinned(path):
        raw=path.read_bytes();expected=blobs[path.relative_to(SOURCE).as_posix()]
        def git_blob(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        mode='raw'
        if git_blob(raw)!=expected:
            assert git_blob(raw.replace(b'\r\n',b'\n'))==expected,str(path);mode='LF_checkout_normalization'
        source_blob_checks.append(dict(path=str(path),pinnedGitBlob=expected,mode=mode));return bind(path)
    bind(HERE/'build.py');bind(ROOT/'artifacts/trust-source-pin-normalization-failed-v1.json')
    bind(__file__);bind(HERE/'TrustStoreAudit.java')
    directory=SOURCE/'make/data/cacerts';files=sorted(path for path in directory.iterdir() if path.is_file() and not path.name.startswith('.'))
    for path in files:pinned(path)
    generator=SOURCE/'make/jdk/src/classes/build/tools/generatecacerts/GenerateCacerts.java';pinned(generator)
    for name in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):pinned(SOURCE/name)
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(command,name):
        command=list(map(str,command));bind(command[0]);process=subprocess.run(command,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(process.stdout+process.stderr);commands.append(dict(command=command,exitCode=process.returncode,log=bind(log)));assert process.returncode==0,str(log);return process.stdout
    classes=out/'classes';run([JDK/'bin/javac.exe','-d',classes,generator,HERE/'TrustStoreAudit.java'],'compile-source-generator-and-auditor')
    for suffix in ('a','b'):run([JDK/'bin/java.exe','-cp',classes,'build.tools.generatecacerts.GenerateCacerts',directory,out/('cacerts-'+suffix)],'generate-'+suffix)
    a,b=binding(out/'cacerts-a'),binding(out/'cacerts-b');assert a['bytes']==b['bytes'] and a['sha256']==b['sha256']
    review=datetime.now(timezone.utc).isoformat();audit=json.loads(run([JDK/'bin/java.exe','-cp',classes,'TrustStoreAudit',directory,out/'cacerts-a',review],'audit-source-store'))
    assert audit['sourceCertificates']==len([path for path in files if path.name!='README']) and audit['allDerAndAliasesMatched'] and audit['onlyCertificateEntries'] and audit['sourceNotBeforeCreationDatesMatched'] and audit['wrongPasswordRejected'] and audit['tamperedDigestRejected']
    value=dict(schema=1,status='built_and_inventoried_pinned_source_trust_candidate_not_approved_for_authentication',sourceCommit=PIN,
               outputDirectory=str(out),reviewTimeUtc=review,sourceFiles=[binding(path) for path in files],store=a,secondStore=b,
               independentlyGeneratedStoresIdentical=True,sourceGitBlobChecks=source_blob_checks,allSourcePinsVerified=True,audit=audit,securityPolicyReviewed=False,currentRootProgramMembershipVerified=False,
               expiredRootsSilentlyRemoved=False,hostTrustStoreCopied=False,privateKeysIncluded=False,integratedIntoGpu149=False,
               consoleTested=False,tlsVerifiedOnPs4=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,
               scope='Exact upstream source CA inventory and deterministic JKS generation with DER/alias/date checks and integrity failures. Review-time expired entries are recorded without silently changing the pinned source list. This is a candidate artifact, not approved current trust policy, chain/hostname verification, console TLS, entropy security or authentication. No host/user trust store or private keys read.')
    for row in inputs.values():assert binding(row['path'])==row
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],report=str(target),certificates=audit['sourceCertificates'],expired=audit['expiredAtReviewTime'],store=a)))

if __name__=='__main__':main()
