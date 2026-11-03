"""AliLauncher by AliHashemYT. Preserve old runtime and verify new providers."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game237/checks.py'
text=runpy.run_path(str(source),run_name='derive238')['text'].replace('dev237','dev238').replace('v237','v238').replace("output('minecraft263-game237-checks')","output('minecraft263-game238-checks')").replace("'minecraft263-game237-source-checks-v1.json'","'minecraft263-game238-source-checks-v1.json'")
text=text.replace("'orbis_zero_builtin_java.o'}","'orbis_zero_builtin_java.o','builtin-table.o'}")
text=text.replace("assert game['preflight']==oldGame['preflight'] and game['image']==oldGame['image'] and game['packaged']==oldGame['packaged']", "assert game['image']==oldGame['image']\n        bootstrap=json.loads((ROOT/'artifacts/minecraft263-bootstrap-v238.json').read_text(encoding='utf8'))\n        assert game['preflight']==bootstrap['preflight'] and game['packaged']==bootstrap['packaged'] and game['classpath']==bootstrap['classpath']")
text=text.replace("'artifacts/minecraft263-verifier-v238.json'","'artifacts/minecraft263-verifier-v237.json'").replace("'artifacts/minecraft263-verifier-host-v238.json'","'artifacts/minecraft263-verifier-host-v237.json'")
text=text.replace("assert verifier['archive']['path'] in game['linkCommand']", "assert bootstrap['archive']['path'] in game['linkCommand'] and bootstrap['glArchive']['path'] in game['linkCommand']")
anchor="        result.update(genuineVerifierHostReceipt=";assert text.count(anchor)==1
text=text.replace(anchor,"""        extra=json.loads((ROOT/'artifacts/minecraft263-host-checks-v238.json').read_text(encoding='utf8'))
        assert extra['totalFilesystemChecks']==425 and extra['missingGlContextRejected'] and extra['unknownGlSymbolReturnedZero']
        for row in [bootstrap['archive'],bootstrap['glArchive'],*bootstrap['sources'],*bootstrap['mesaArchives']]:assert bind(row['path'])==row
        assert all(symbol in exports for symbol in ['JNI_OnLoad_lwjgl_opengl','Java_sun_nio_fs_UnixNativeDispatcher_mkdir0','Java_sun_nio_fs_UnixNativeDispatcher_rename0','Java_sun_nio_fs_UnixNativeDispatcher_lstat0','eglGetProcAddress'])
        result.update(host238Receipt=bind(ROOT/'artifacts/minecraft263-host-checks-v238.json'),realOpenGLJniLinked=True,allSixMutationBindingsLinked=True,game263PreflightRebuilt=True)
"""+anchor)
text=text.replace('java25ImageAndProvidersUnchanged=True','java25ImageAndExistingNonGlProvidersUnchanged=True')
exec(compile(text,str(source)+'-derived238','exec'))
