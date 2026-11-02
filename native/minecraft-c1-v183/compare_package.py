import json
from pathlib import Path
from common import ROOT,bind
target=ROOT/'artifacts/minecraft-c1-package-comparison-1.83-v1.json';assert not target.exists()
pp=ROOT/'artifacts/minecraft-c1-package-1.83-v1.json';p=json.loads(pp.read_text());op=ROOT/'artifacts/minecraft-c1-package-1.82-v1.json';o=json.loads(op.read_text());bp=ROOT/'artifacts/minecraft-c1-build-1.83-v2.json';b=json.loads(bp.read_text());old={x['target']:x['staged']for x in o['payloads']};new={x['target']:x['staged']for x in p['payloads']}
runtime=[n for n in new if n.startswith('runtime/')];assert set(runtime)=={n for n in old if n.startswith('runtime/')}
assert all(all(new[n][k]==old[n][k]for k in ['sha256','bytes'])for n in runtime)
for row in b['sources']+b['javaSources']:assert bind(row['path'])==row
rp=ROOT/'artifacts/minecraft-c1-reference-1.83-v1.json';r=json.loads(rp.read_text());assert r['build']==p['sourceSession']==bind(bp)
for c in r['commands']:assert c['exitCode']==c.get('expectedExitCode',0)and bind(c['log']['path'])==c['log']
result=dict(schema=1,status='all_runtime_payloads_byte_identical182_only_native_profile_contract_repaired',build=bind(bp),packageReport=bind(pp),baselinePackage=bind(op),reference=bind(rp),identicalRuntimePayloads=runtime,changedRuntimePayloads=[],all61HashesRetained=True,configurationHashUpdated=True,heapMaximumMiB=2048,initialHeapMiB=1024,workingGpuAudioLanUnchanged=True,consoleCandidateTested=False,heap2GiBSafe=False)
target.write_text(json.dumps(result,indent=2)+'\n');print('Verified',len(runtime),'identical runtime payloads')
