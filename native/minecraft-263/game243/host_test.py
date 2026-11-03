"""AliLauncher by AliHashemYT. Reproduce stale pins with the real SHA function."""
import json,shutil
from contract import *
from common import report

def main():
    out=output('minecraft263-host243');baseline=json.loads((ROOT/'artifacts/minecraft263-game-build-v242.json').read_text());package=json.loads((ROOT/'artifacts/alilauncher-dev242-package-v1.json').read_text())
    stage=Path(package['outputDirectory'])/'package';header=Path(baseline['outputDirectory'])/'java25_identity.h';content=Path('G:/OrbisCraft-Builds/minecraft263-content');commands=[]
    rejected=False
    try:verify(header,baseline)
    except AssertionError:rejected=True
    assert rejected
    old=out/'old';fixed=out/'fixed';old.mkdir();fixed.mkdir();shutil.copyfile(header,old/header.name)
    oldExe,c=compile_reference(old/header.name,old);commands.append(c);oldResult,c=execute(oldExe,stage,content,old,'reproduce-stale-early-pin-and-altered-dependency-path',expectedFailures=1);commands.append(c)
    assert oldResult['earlyImageCode']==0 and oldResult['earlyJarCode']==oldResult['hostEproto']!=0
    assert oldResult['tableFailureMask']==1<<17
    (fixed/header.name).write_text(unified_header(header.read_text(),baseline['preflight']),encoding='utf8');assert verify(fixed/header.name,baseline)['earlyImageAndBootAliasesUseSameInputTable']
    sample=r'\"appVersion\":\"0.22\" datafixerupper/10.0.22/ dependency/10.0.21/'
    assert advance_markers(sample)==r'\"appVersion\":\"0.23\" datafixerupper/10.0.22/ dependency/10.0.21/'
    exe,c=compile_reference(fixed/header.name,fixed);commands.append(c);fixedResult,c=execute(exe,stage,content,fixed,'execute-corrected-early-and-all61-hashes');commands.append(c)
    assert fixedResult['earlyImageCode']==fixedResult['earlyJarCode']==0
    corrupted=out/'corrupt-app0';(corrupted/'game263').mkdir(parents=True);(corrupted/'jre25/lib').mkdir(parents=True)
    shutil.copyfile(stage/'jre25/lib/modules',corrupted/'jre25/lib/modules');data=bytearray((stage/'game263/boot.jar').read_bytes());data[len(data)//2]^=1;(corrupted/'game263/boot.jar').write_bytes(data)
    c=run([exe,corrupted,content,'early-only'],fixed,'reject-same-size-corrupted-boot-payload',60);commands.append(c);assert not c['exitCode'];corrupt=json.loads(Path(c['log']['path']).read_text());assert corrupt['earlyImageCode']==0 and corrupt['earlyJarCode']==corrupt['hostEproto']!=0
    report('minecraft263-host-checks-v243.json',dict(schema=1,status='compiled_native_early_hash_regression_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,physical242MismatchReproduced=True,alteredDatafixerupperPathReproduced=True,dependencySafeDiagnosticVersionReplacement=True,staticContractRejectedOldIndependentPins=True,correctedEarlyAnd61TablePassed=True,sameSizeCorruptionStillRejected=True,originalFileHashImplementationExecuted=True,baseline=oldResult,fixed=fixedResult,corrupt=corrupt,bootPayloadUnchanged=bind(stage/'game263/boot.jar'),physicalPs4Tested=False,titleScreenVerified=False))
if __name__=='__main__':main()
