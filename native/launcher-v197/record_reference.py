from common import ROOT,HERE,bind
from pathlib import Path
import json
build=ROOT/'artifacts/native-launcher-build-1.86-v4.json';b=json.loads(build.read_text())
for row in [b['executable'],b['observerJar'],*b['sources'],*b['javaSources']]:assert bind(row['path'])==row,'Changed consumed input '+row['path']
host=Path('H:/PS4-Java-Builds/launcher-core-reference-1.86/run-20261023T054024480398Z/receipt.json');assert all(x['exitCode']==0 for x in json.loads(host.read_text())['commands'])
checks=['native-launcher-input-reference-1.86-v2.json','native-launcher-auth-reference-1.86-v4.json','native-launcher-services-reference-1.86-v3.json','native-fabric-combined-reference-1.86-v3.json','native-fabric-seed-1.86-v2.json','native-launcher-baseline-1.85-evidence-v1.json']
result=dict(schema=1,status='native_link_and_PC_component_integration_candidate_physical_tests_required',build=bind(build),coreHostReference=bind(host),components=[bind(ROOT/'artifacts'/n)for n in checks],oneJvmPerProcess=True,physicalPs4Verified=False,fullLicensedGamePhysicallyVerified=False,moddedGameplayPhysicallyVerified=False,implementationReport=bind(ROOT/'docs/native-launcher-1.86.md'),inheritedBinaryRedistributionReady=False,remaining=['Physical launcher input','Physical Fabric/mod/controller/gameplay','Physical sign-in app-name confirmation','Physical entitlement/full game','Physical encrypted vault/refresh','Complete instance backup/import controller UI','Rich mod/project images/details','Remaining requested performance mods','Additional supported native game versions'])
target=ROOT/'artifacts/native-launcher-reference-1.86-v2.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
