"""AliLauncher by AliHashemYT. Genuine Authlib failure semantics and HTTPS."""
import json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-host245');commands=[];game=json.loads((ROOT/'artifacts/minecraft263-game-build-v244.json').read_text())
    byTarget={r['target']:r['file'] for r in game['preflight']};jars=[byTarget[t] for t in game['classpath']]
    for r in jars:assert bind(r['path'])==r
    cp=os.pathsep.join(r['path'] for r in jars);classes=out/'classes'
    r=run([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,HERE/'game245/NetworkStartup245.java',HERE/'game245/AuthlibReference245.java'],out,'compile-genuine-authlib-reference-and-public-discovery',120);commands.append(r);assert not r['exitCode'],r['log']['path']
    r=run([JDK/'java.exe','-cp',str(classes)+os.pathsep+cp,'org.alilauncher.port263.AuthlibReference245','public-https'],out,'execute-authlib-linkage-error-semantics-and-real-public-https',90);commands.append(r)
    text=Path(r['log']['path']).read_text(encoding='utf8');assert not r['exitCode'],r['log']['path'];assert 'AUTHLIB245_REFERENCE_PASSED' in text and 'ALI245_PUBLIC_DISCOVERY_PASS' in text
    report('minecraft263-host-checks-v245.json',dict(schema=1,status='actual_authlib_failure_behavior_and_public_HTTPS_passed_PC_only',directory=str(out),commands=commands,actualAuthlibJar=next(r for t,r in byTarget.items() if '/authlib/' in t),scheduledLinkageErrorReadinessHangReproduced=True,normalAuthlibFallbackPreserved=True,realPublicDiscoveryHttps=True,defaultCertificateValidation=True,accountOrTokenUsed=False,ownershipChecked=False,nativePs4NetworkTested=False,ps4TitleVerified=False,classes=str(classes)))
if __name__=='__main__':main()
