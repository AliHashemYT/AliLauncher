"""AliLauncher by AliHashemYT. Retain runtime checks and test early native pins."""
import runpy,sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'game242'))
source=Path(__file__).resolve().parents[1]/'game242/checks.py'
text=runpy.run_path(str(source),run_name='derive243')['text'].replace('dev242','dev243').replace('v242','v243').replace("output('minecraft263-game242-checks')","output('minecraft263-game243-checks')").replace('minecraft263-game242-source-checks','minecraft263-game243-source-checks')
for name in ['minecraft263-host-checks','minecraft263-observer-components']:
    text=text.replace(name+'-v243.json',name+'-v242.json')
anchor='        result.update(startupObserverHostReceipt='
assert text.count(anchor)==1
text=text.replace(anchor,"""        from contract import verify
        early=verify(Path(game['outputDirectory'])/'java25_identity.h',game)
        hashHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v243.json').read_text())
        assert hashHost['physical242MismatchReproduced'] and hashHost['correctedEarlyAnd61TablePassed'] and hashHost['sameSizeCorruptionStillRejected']
        old242=json.loads((ROOT/'artifacts/minecraft263-game-build-v242.json').read_text())
        assert game['preflight']==old242['preflight'] and game['packaged']==old242['packaged'] and game['classpath']==old242['classpath']
        assert game['startupObserver']==old242['startupObserver']
        assert game['startupObserver']['jar']['sha256'].encode() in Path(game['executable']['path']).read_bytes()
        assert 'hash-game-boot-jar' in main
        import re
        assert re.search(r'"-Djava.class.path=([^"\\n]+)"',main)[1].split(':')==game['classpath']
        result.update(earlyPreflightContract=early,all61InputsAndBootPayloadUnchangedFrom242=True,compiledHashRegressionReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v243.json'))
"""+anchor)
exec(compile(text,str(source)+'-derived243','exec'))
