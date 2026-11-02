"""PC checks and official public content preparation; no game execution or account access."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, subprocess, urllib.request, argparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
BASE=ROOT/'native/launcher-v215/services'

def bind(path):
    p=Path(path).resolve()
    with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    cli=argparse.ArgumentParser();cli.add_argument('--live',action='store_true');cli.add_argument('--content-root',type=Path);args=cli.parse_args()
    stamp=datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out=Path('G:/OrbisCraft-Builds/legacy189')/stamp;out.mkdir(parents=True)
    classes=out/'classes';env=dict(os.environ)
    for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
    steps=[]
    def run(command,name,timeout=1200):
        result=subprocess.run(list(map(str,command)),capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=timeout)
        log=out/(name+'.log');log.write_text(result.stdout+result.stderr,encoding='utf8');steps.append(dict(command=list(map(str,command)),exitCode=result.returncode,log=bind(log)))
        if result.returncode: raise RuntimeError(str(log))
    sources=[HERE/'Legacy189Content.java',HERE/'Legacy189Reference.java',BASE/'Json.java',BASE/'TrustedHttps.java']; source_bindings=[bind(p) for p in sources]
    run([JDK/'javac.exe','-Xlint:all','-d',classes,*sources],'compile')
    image_path=ROOT/'artifacts/java-minecraft-world-image-v3.json';image=json.loads(image_path.read_text())
    run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','-XDstringConcat=inline','-d',out/'native-classes',*sources],'compile-sparse-Orbis-runtime')
    run([JDK/'java.exe','-Xverify:all','-cp',classes,'org.ps4java.legacy189.Legacy189Reference','fixtures',out/'fixtures'],'fixtures')
    result=dict(schema=1,status='PC_only_fixture_pass',createdUtc=datetime.now(timezone.utc).isoformat(),sources=source_bindings,verificationScript=bind(HERE/'verify.py'),sparseRuntimeImage=bind(image_path),commands=steps,fixtureResult=bind(out/'fixtures/reference-result.json'),physicalPs4=False,gameStarted=False,consoleDataTouched=False,proprietaryFilesPackaged=False)
    if args.live:
        content=args.content_root or out/'content'
        run([JDK/'java.exe','-Xverify:all','-Xmx512m','-Dps4java.trustStore='+str(JDK.parent/'lib/security/cacerts'),'-cp',classes,'org.ps4java.legacy189.Legacy189Reference','live',content],'live-content',timeout=3600)
        result.update(status='PC_only_official_content_and_fixture_pass',liveContentResult=bind(content/'reference-result.json'),launchPlan=bind(content/'shared/1.8.9/launch-plan.json'),installedReceipt=bind(content/'shared/1.8.9/installed.json'))
        metadata=json.loads((content/'metadata/1.8.9.json').read_text())
        result['officialMetadata']=dict(url='https://piston-meta.mojang.com/v1/packages/d546f1707a3f2b7d034eece5ea2e311eda875787/1.8.9.json',sha1='d546f1707a3f2b7d034eece5ea2e311eda875787',file=bind(content/'metadata/1.8.9.json'),client=metadata['downloads']['client'],assetIndex=metadata['assetIndex'])
    if source_bindings != [bind(p) for p in sources]:raise RuntimeError('Sources changed during verification; rerun before using receipt')
    receipt=out/'receipt.json';receipt.write_text(json.dumps(result,indent=2)+'\n');print(receipt)

if __name__=='__main__':main()
