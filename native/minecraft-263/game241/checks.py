"""AliLauncher by AliHashemYT. One explicit VMA delta; retain other checks."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game240/checks.py'
text=runpy.run_path(str(source),run_name='derive241')['text'].replace('dev240','dev241').replace('v240','v241').replace("output('minecraft263-game240-checks')","output('minecraft263-game241-checks')").replace("'minecraft263-game240-source-checks-v1.json'","'minecraft263-game241-source-checks-v1.json'")
# The Vulkan dispatch host proof is retained as-is; VMA has its own new proof.
text=text.replace("'artifacts/minecraft263-host-checks-v241.json'","'artifacts/minecraft263-host-checks-v240.json'")
anchor="        assert game['preflight']==bootstrap['preflight'] and game['packaged']==bootstrap['packaged'] and game['classpath']==bootstrap['classpath']";assert text.count(anchor)==1
new="""        vma=json.loads((ROOT/'artifacts/minecraft263-vma-components-v241.json').read_text(encoding='utf8'))
        provider=game['vmaProvider']
        expectedPreflight=[dict(r,target=provider['target'],file=vma['jar']) if r['target']==provider['originalTarget'] else r for r in bootstrap['preflight']]
        expectedPackaged=[*bootstrap['packaged'],dict(target=provider['target'].removeprefix('/app0/'),file=vma['jar'])]
        expectedClasspath=[provider['target'] if p==provider['originalTarget'] else p for p in bootstrap['classpath']]
        assert game['preflight']==expectedPreflight and game['packaged']==expectedPackaged and game['classpath']==expectedClasspath
"""
text=text.replace(anchor,new)
a="assert game['preflight']==baseline['preflight'] and game['packaged']==baseline['packaged'] and game['classpath']==baseline['classpath']";assert text.count(a)==1;text=text.replace(a,"assert game['preflight']==expectedPreflight and game['packaged']==expectedPackaged and game['classpath']==expectedClasspath")
a="assert game['preflight']==json.loads((ROOT/'artifacts/minecraft263-game-build-v239.json').read_text(encoding='utf8'))['preflight']";assert text.count(a)==1;text=text.replace(a,"assert game['preflight']==expectedPreflight")
text=text.replace('all61GameInputsUnchangedFrom238=True','all60OtherGameInputsUnchangedAndVmaContractRebuilt=True')
anchor='        result.update(loader240HostReceipt=';assert text.count(anchor)==1
text=text.replace(anchor,"""        vmaHost=json.loads((ROOT/'artifacts/minecraft263-host-checks-v241.json').read_text(encoding='utf8'))
        assert vmaHost['actualClientAllocatorMethodExecuted'] and vmaHost['actualHostVulkanDevice'] and not vmaHost['gpuOrIcdSimulated'] and vmaHost['buffersAllocatedMappedFreed']==3
        assert vmaHost['all28TargetNativeJavaFunctionOffsetsMatched'] and not vmaHost['nativeAssertionsDisabled']
        for row in [vma['jar'],vma['patchedSource'],vma['nativeHeader']]:assert bind(row['path'])==row
        native=json.loads((ROOT/'artifacts/minecraft263-native-modules-v1.json').read_text(encoding='utf8'))
        originalVma=next(r['archive'] for r in native['modules'] if r['module']=='vma');assert bind(originalVma['path'])==originalVma and originalVma['path'] in game['linkCommand']
        identity=Path(game['outputDirectory'])/'java25_identity.h';body=identity.read_text(encoding='utf8')
        assert vma['jar']['sha256'] in body and provider['target'] in body and provider['target'] in main and provider['originalTarget'] not in main
        assert len(game['preflight'])==61
        result.update(vma241HostReceipt=bind(ROOT/'artifacts/minecraft263-host-checks-v241.json'),vmaNativeArchiveUnchanged=True,vmaFunctionTableFieldFixed=True,vma61InputPreflightRebuilt=True,nativeAssertionsDisabled=False)
"""+anchor)
exec(compile(text,str(source)+'-derived241','exec'))
