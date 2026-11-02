from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile

bp=ROOT/'artifacts/native-launcher-build-2.02-v5.json';b=json.loads(bp.read_text());out=Path(b['outputDirectory'])
mp=ROOT/'artifacts/launcher-mod-compat-2.02-v1.json';m=json.loads(mp.read_text());gp=ROOT/'artifacts/launcher-gpu-va-2.02-v1.json';g=json.loads(gp.read_text())
assert b['modCompatibilityPolicy']==bind(mp) and b['gpuVaPolicy']==bind(gp)
assert b['minecraftLaunchPayloads']['runtime/fabric/fabric-loader-0.16.14-orbis.3.jar']==m['derivedLoader']
assert not any('fabric-loader-'in n and 'orbis.3.jar'not in n for n in b['minecraftLaunchPayloads'])
assert g['archive']['sha256']in(out/'identity.h').read_text() and g['baselineArchive']['sha256']not in(out/'identity.h').read_text()
link=next(c['command']for c in b['commands']if '-pie'in c['command']);assert link.count(g['archive']['path'])==1 and g['baselineArchive']['path']not in link
bootstrap=(out/'zero_bootstrap_gpu.cpp').read_text()
for namespace in ['jdk.internal.org.objectweb.asm','jdk.internal.org.objectweb.asm.tree']:
 assert '--add-exports=java.base/'+namespace+'=ALL-UNNAMED'in bootstrap
pack=json.loads((ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json').read_text());modRows=[]
for row in pack['files']:
 if '/mods/'in row['packagePath']:
  assert b['minecraftLaunchPayloads'][row['packagePath']]=={k:row[k]for k in ['path','bytes','sha256']};modRows.append(row['packagePath'])
assert len(modRows)==49
for name in ['ModCompatibility.java','OrbisControllerIdentity.java']:
 assert (out/'java-source'/name).read_bytes()==(HERE/'fabric'/name).read_bytes()
with zipfile.ZipFile(b['observerJar']['path']) as z:
 assert all('org/ps4java/launch/'+c+'.class'in z.namelist()for c in ['ModCompatibility','OrbisControllerIdentity'])
combined=ROOT/'artifacts/native-fabric-combined-reference-2.02-v7.json';c=json.loads(combined.read_text());assert c['finalBuild']==bind(bp)
logs=''.join(Path(r['log']['path']).read_text(errors='replace')for r in c['commands'])
for marker in ['ORBIS_MOD_COMPAT applied=immediatelyfast-public-api methods=2','ORBIS_MOD_COMPAT applied=orbis-ds4-platform-type methods=1','matchedBatchPairs=10000','unknownHashUntouched=true']:
 assert marker in logs
target=ROOT/'artifacts/launcher-mod-compat-integration-2.02-v1.json';assert not target.exists()
target.write_text(json.dumps(dict(schema=1,status='final_loader_mod_adapters_driver_hash_PC_bound_not_physical_pass',build=bind(bp),modPolicy=bind(mp),gpuPolicy=bind(gp),gpuReference=bind(ROOT/'artifacts/launcher-gpu-va-reference-2.02-v1.json'),combinedReference=bind(combined),unchangedModPaths=modRows,finalDriverIdentityMatchesActualArchive=True,physicalPs4Verified=False,controllerFpsImprovementMeasured=False,graphicsFaultFixedOnConsole=False),indent=2)+'\n',encoding='utf-8');print(target)
