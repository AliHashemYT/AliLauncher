"""AliLauncher by AliHashemYT. Exact native binding and preservation checks."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game238/checks.py'
text=runpy.run_path(str(source),run_name='derive239')['text'].replace('dev238','dev239').replace('v238','v239').replace("output('minecraft263-game238-checks')","output('minecraft263-game239-checks')").replace("'minecraft263-game238-source-checks-v1.json'","'minecraft263-game239-source-checks-v1.json'")
# Preserve the exact2.38 GL/mutation host proof; the new realpath/ZIPFS proof
# is checked separately and never substituted for physical PS4 evidence.
text=text.replace("'artifacts/minecraft263-host-checks-v239.json'","'artifacts/minecraft263-host-checks-v238.json'")
anchor="        result.update(host238Receipt=";assert text.count(anchor)==1
text=text.replace(anchor,"""        newHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v239.json').read_text(encoding='utf8'))
        assert newHost['actualJava25JniByteArrays'] and newHost['sourceBuiltBsdZipfs'] and newHost['archiveHashesUnchanged'] and newHost['shaderFilesRead']>0
        assert 'Java_sun_nio_fs_UnixNativeDispatcher_realpath0' in exports
        baseline=json.loads((ROOT/'artifacts/minecraft263-game-build-v238.json').read_text(encoding='utf8'))
        assert game['preflight']==baseline['preflight'] and game['packaged']==baseline['packaged'] and game['classpath']==baseline['classpath']
        result.update(realpath239HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v239.json'),realpath239NativeBindingLinked=True,all61GameInputsUnchangedFrom238=True)
"""+anchor)
exec(compile(text,str(source)+'-derived239','exec'))
