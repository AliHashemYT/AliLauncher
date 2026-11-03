"""AliLauncher by AliHashemYT. Retain VMA proof and verify bounded observations."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game241/checks.py'
text=runpy.run_path(str(source),run_name='derive242')['text'].replace('dev241','dev242').replace('v241','v242').replace("output('minecraft263-game241-checks')","output('minecraft263-game242-checks')").replace("'minecraft263-game241-source-checks-v1.json'","'minecraft263-game242-source-checks-v1.json'")
# Keep every existing upstream/host proof fixed. Only boot.jar changes here.
text=text.replace("'artifacts/minecraft263-vma-components-v242.json'","'artifacts/minecraft263-vma-components-v241.json'").replace("'artifacts/minecraft263-host-checks-v242.json'","'artifacts/minecraft263-host-checks-v241.json'")
text=text.replace('all60OtherGameInputsUnchangedAndVmaContractRebuilt=True','all59OtherGameInputsUnchangedWithVmaAndObserverContractsRebuilt=True')
anchor="        assert game['preflight']==expectedPreflight and game['packaged']==expectedPackaged and game['classpath']==expectedClasspath";assert text.count(anchor)==2
text=text.replace(anchor,"""        observation=json.loads((ROOT/'artifacts/minecraft263-observer-components-v242.json').read_text(encoding='utf8'))
        expectedPreflight=[dict(r,file=observation['jar']) if r['target']=='/app0/game263/boot.jar' else r for r in expectedPreflight]
        expectedPackaged=[dict(r,file=observation['jar']) if r['target']=='game263/boot.jar' else r for r in expectedPackaged]
"""+anchor,1)
anchor='        result.update(vma241HostReceipt=';assert text.count(anchor)==1
text=text.replace(anchor,"""        from verify_hooks import verify
        hooks=verify(game['executable']['path'])
        observerHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v242.json').read_text(encoding='utf8'))
        assert observerHost['actualJvmThreadDumpExecuted'] and observerHost['nativeArgsReturnsAndOutputUnchanged'] and not observerHost['gameDeadlineAdded']
        for row in [observation['jar'],observation['source'],observation['boundarySource'],game['startupObserver']['hookObject']]:assert bind(row['path'])==row
        assert len(game['preflight'])==61
        assert 'startup-observer-start-result' in main and 'startup-observer-stop-result' in main
        result.update(startupObserverHostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v242.json'),nativeFunctionRegistrations=hooks,gameDeadlineAdded=False,hangCauseConfirmed=False)
"""+anchor)
exec(compile(text,str(source)+'-derived242','exec'))
