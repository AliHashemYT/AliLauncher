"""AliLauncher by AliHashemYT. Retained providers plus exact new dispatcher."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game239/checks.py'
text=runpy.run_path(str(source),run_name='derive240')['text'].replace('dev239','dev240').replace('v239','v240').replace("output('minecraft263-game239-checks')","output('minecraft263-game240-checks')").replace("'minecraft263-game239-source-checks-v1.json'","'minecraft263-game240-source-checks-v1.json'")
text=text.replace("'artifacts/minecraft263-bootstrap-v240.json'","'artifacts/minecraft263-bootstrap-v239.json'").replace("'artifacts/minecraft263-host-checks-v240.json'","'artifacts/minecraft263-host-checks-v239.json'")
anchor="        result.update(realpath239HostReceipt=";assert text.count(anchor)==1
text=text.replace(anchor,"""        current=json.loads((ROOT/'artifacts/minecraft263-host-checks-v240.json').read_text(encoding='utf8'))
        assert current['actualClientPrivateLayerMethodExecuted'] and current['originalLayerFailureReproduced'] and current['patchedTruthfulEmptyList'] and current['unsupportedRequestedLayerStillRejected']
        assert current['normalNativeZeroExitPreserved'] and current['normalPresentedQuitDoesNotShowStartupFailure']
        assert game['preflight']==json.loads((ROOT/'artifacts/minecraft263-game-build-v239.json').read_text(encoding='utf8'))['preflight']
        loader=game['loaderProvider']
        for row in [loader['source'],loader['header'],loader['originalSource'],loader['originalHeader'],loader['object']]:assert bind(row['path'])==row
        assert loader['object']['path'] in game['linkCommand'] and loader['baselineObject']['path'] not in game['linkCommand']
        assert ' ali240_vulkan_marker' in exports and ' ali240_presentation_counts' in exports
        assert 'presentation-acknowledged-at-exit' in main and 'outcome.code=result' in main
        assert 'ali240_read_notice' in platform and 'ali240_notice_text' in platform
        result.update(loader240HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v240.json'),loaderGlobalDispatchRecompiled=True,nativeZeroExitPreserved=True,zeroFrameNoticeInFrontend=True)
"""+anchor)
exec(compile(text,str(source)+'-derived240','exec'))
