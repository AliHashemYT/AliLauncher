"""AliLauncher by AliHashemYT. Repeat preservation checks with real verifier."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game236/checks.py'
text=source.read_text(encoding='utf8').replace('dev236','dev237').replace('v236','v237').replace("output('minecraft263-game236-checks')","output('minecraft263-game237-checks')").replace("'minecraft263-game236-source-checks-v1.json'","'minecraft263-game237-source-checks-v1.json'")
text=text.replace("{'game-main.o','transaction.o','handoff.o'}","{'game-main.o','transaction.o','handoff.o','orbis_zero_builtin_java.o'}")
anchor="        result.update(status='PC_checks_passed_not_PS4_acceptance'"
assert text.count(anchor)==1
text=text.replace(anchor,"""        verifier=json.loads((ROOT/'artifacts/minecraft263-verifier-v237.json').read_text(encoding='utf8'))
        host=json.loads((ROOT/'artifacts/minecraft263-verifier-host-v237.json').read_text(encoding='utf8'))
        assert host['genuineNativeVerifierCalls']==20 and host['invalidLegacyClassRejected'] and not host['verificationDisabled']
        for row in [verifier['archive'],*verifier['objects'],*verifier['sources']]:assert bind(row['path'])==row
        assert verifier['archive']['path'] in game['linkCommand']
        exports=checked([LLVM/'llvm-nm.exe','--defined-only','--extern-only',game['executable']['path']],'verify-genuine-inference-verifier-linked')
        assert ' VerifyClassForMajorVersion' in exports and ' ali237_verify' in exports
        assert all(s not in main for s in ['-Xverify:none','-noverify','BytecodeVerificationRemote=false','-XX:-BytecodeVerification'])
        result.update(genuineVerifierHostReceipt=bind(ROOT/'artifacts/minecraft263-verifier-host-v237.json'),verificationDisabled=False)
"""+anchor,1)
exec(compile(text,str(source)+'-derived237','exec'))
