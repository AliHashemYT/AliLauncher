"""AliLauncher by AliHashemYT. Reproduce missing policy, verify genuine repair.

Runs an actual host Java25 image with and without the config. Host JNI and
modules stay host-native. This checks the failure/repair, NOT Orbis networking.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,shutil,subprocess
from security_policy import ROOT,SOURCE,install,digest

def main():
    out=Path('G:/OrbisCraft-Builds/security-policy251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    host=ROOT/'.deps/jdk25-host/jdk-25.0.1+8';image=out/'host-image'
    shutil.copytree(host,image)
    # Remove only this disposable copy's policy, never the development JDK.
    target=image/'conf/security/policy';assert target.resolve().is_relative_to(out.resolve());shutil.rmtree(target)
    classes=out/'classes';src=Path(__file__).parent/'SecurityPolicyReference.java'
    subprocess.run([host/'bin/javac.exe','--release','25','-d',classes,src],check=True,capture_output=True)
    cmd=[image/'bin/java.exe','-cp',classes,'SecurityPolicyReference']
    failed=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
    assert failed.returncode and "Can't read cryptographic policy directory" in failed.stderr
    (out/'missing-policy.log').write_text(failed.stdout+failed.stderr,encoding='utf8')
    rows=install(image)
    passed=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
    (out/'repaired-policy.log').write_text(passed.stdout+passed.stderr,encoding='utf8')
    assert not passed.returncode and 'STANDARD_JCE_JSSE_INITIALIZED' in passed.stdout,passed.stderr
    # The actual module image/native libraries are never altered by this fix.
    assert digest(image/'lib/modules')==digest(host/'lib/modules')
    result=dict(schema=1,status='host_Java25_reproduced_and_repaired_not_PS4',missingPolicyReproduced=True,standardAes256Passed=True,standardJsseInitialized=True,securityClassesPatched=False,trustValidationDisabled=False,hostModulesUnchanged=True,physicalPS4Tested=False,policyFiles=rows,outputDirectory=str(out),sources=[dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))for p in [src,Path(__file__),Path(__file__).with_name('security_policy.py')]])
    receipt=ROOT/'artifacts/java25-security-policy251-reference.json';receipt.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(receipt)
if __name__=='__main__':main()
