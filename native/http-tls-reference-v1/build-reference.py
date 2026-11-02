"""Exercise production HTTP parser/owning stream over actual host SSLEngine loopback."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, subprocess

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)

def main():
    target=ROOT/'artifacts/http-tls-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/http-tls-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs=[binding(__file__),binding(HERE/'Ps4TlsInputStream.java'),binding(HERE/'HttpTlsReference.java')]
    def read(path):
        row=binding(path);inputs.append(row);return json.loads(Path(path).read_text())
    tls=read(ROOT/'artifacts/java-tls-loopback-reference-v1.json');http=read(ROOT/'artifacts/http-response-reference-v1.json')
    image=read(ROOT/'artifacts/java-ec-image-v1.json');ec=read(ROOT/'artifacts/java-ec-source-v1.json')
    for row in [tls['probeJar'],http['componentJar'],*image['moduleArchives'].values(),*ec['classFiles']]:
        assert binding(row['path'])==row;inputs.append(row)
    environment=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):environment.pop(name,None)
    commands=[]
    def run(command,name):
        command=list(map(str,command));result=subprocess.run(command,cwd=out,env=environment,capture_output=True,text=True,timeout=90)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr);commands.append(dict(command=command,exitCode=result.returncode,log=binding(log)))
        assert result.returncode==0,result.stdout+result.stderr
        return result.stdout
    cp=os.pathsep.join([tls['probeJar']['path'],http['componentJar']['path']])
    run([JDK/'bin/javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'final-jmods','--add-modules','java.base,jdk.crypto.ec','-source','17','-target','17','-XDstringConcat=inline','-cp',cp,'-d',out/'classes',HERE/'Ps4TlsInputStream.java',HERE/'HttpTlsReference.java'],'compile-target-adapter-reference')
    text=run([JDK/'bin/java.exe','-Xint','-Xms8m','-Xmx128m','-Djava.net.preferIPv4Stack=true','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','--patch-module','jdk.crypto.ec='+str(Path(ec['outputDirectory'])/'classes'),'-cp',str(out/'classes')+os.pathsep+cp,'HttpTlsReference'],'execute-six-real-tls-http-cases')
    match=re.fullmatch(r'HTTP_TLS_MASK 63 CHECKS ([0-9]+)\s*',text);assert match and int(match[1])>=30
    run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',out/'ps4-tls-input-stream.jar','-C',out/'classes','Ps4TlsInputStream.class'],'package-owning-adapter')
    for name in ('java.exe','javac.exe','jar.exe'):inputs.append(binding(JDK/'bin'/name))
    for row in inputs:assert binding(row['path'])==row
    value=dict(schema=1,status='passed_real_interpreted_host_http_over_tls_loopback',outputDirectory=str(out),checks=int(match[1]),scenarioMask=63,scenarioCount=6,
        tlsJar=tls['probeJar'],httpJar=http['componentJar'],inputAdapterJar=binding(out/'ps4-tls-input-stream.jar'),
        scenarios=['content_length','chunked_extensions_trailers','verified_close_delimited','incomplete_content_length_rejected','truncated_tls_rejected','body_limit_rejected'],
        actualTlsAndHttpComponentsExecuted=True,sourceEcProviderPatched=True,hostInterpreterOnly=True,targetModulesCompiled=True,targetJavaBaseExecuted=False,
        publicTestIdentityOnly=True,connectionsRestrictedToIpv4Loopback=True,hostRandomAlgorithm='SUN:DRBG',liveCredentialsUsed=False,
        workersJoinedAndSocketsClosed=True,systemTrustStoreUsed=False,includedInGpu153=False,consoleTested=False,internetHttpsVerifiedOnPs4=False,nativePlay=False,
        inputs=inputs,commands=commands,scope='Real encrypted host TCP loopback connects the unchanged production TLS and HTTP components through the owning input adapter. Public test identity setup reused by reflection in host harness only. No target execution, external trust/HTTPS, download publishing or auth claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],checks=value['checks'],scenarioCount=6,report=str(target))))

if __name__=='__main__':main()
