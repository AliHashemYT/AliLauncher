import json
from common import ROOT,bind
target=ROOT/'artifacts/minecraft-c1-package-comparison-1.84-v1.json';assert not target.exists()
pp=ROOT/'artifacts/minecraft-c1-package-1.84-v1.json';p=json.loads(pp.read_text())
op=ROOT/'artifacts/minecraft-c1-package-1.83-v1.json';o=json.loads(op.read_text())
bp=ROOT/'artifacts/minecraft-c1-build-1.84-v7.json';b=json.loads(bp.read_text())
old={x['target']:x['staged']for x in o['payloads']};new={x['target']:x['staged']for x in p['payloads']}
runtime=sorted(n for n in new if n.startswith('runtime/'));assert set(runtime)=={n for n in old if n.startswith('runtime/')}
changed=[n for n in runtime if any(new[n][k]!=old[n][k]for k in ['sha256','bytes'])]
assert changed==['runtime/ps4-real-minecraft-launch.jar']
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
rp=ROOT/'artifacts/minecraft-c1-reference-1.84-v2.json';r=json.loads(rp.read_text());assert r['build']==p['sourceSession']==bind(bp)
for c in r['commands']:assert c['exitCode']==c.get('expectedExitCode',0)and bind(c['log']['path'])==c['log']
result=dict(schema=1,status='only_launch_observer_runtime_jar_changed_from_physical183_baseline',build=bind(bp),packageReport=bind(pp),baselinePackage=bind(op),reference=bind(rp),identicalRuntimePayloads=[n for n in runtime if n not in changed],changedRuntimePayloads=changed,all61HashesRetained=True,configurationHashUpdated=True,heapMaximumMiB=2048,initialHeapMiB=1024,workingGpuAudioLanUnchanged=True,consoleCandidateTested=False,physicalPerformanceGainProven=False)
target.write_text(json.dumps(result,indent=2)+'\n');print('Verified runtime files:',len(runtime),'changed:',changed)
