"""AliLauncher — created and maintained by AliHashemYT.
Freeze real combined console evidence and export a sanitized source-repo summary.
"""
from common import *
import shutil,collections
rp=ROOT/'artifacts/java25-lwjgl343-console-results-latest.json';r=json.loads(rp.read_text(encoding='utf8'))
bp=ROOT/'artifacts/java25-lwjgl343-build-v1.json';b=json.loads(bp.read_text(encoding='utf8'))
assert r['physicalCombinedJava25LwjglSdlVulkanPassed'] and not r['minecraftExecuted'] and len(r['runs'])==1
x=r['runs'][0];assert x['verified'] and x['runId']=='3027715842' and x['sdlRunId']=='7425321923'
assert b['buildId']=='alilauncher-java25-lwjgl-fa4a03f7457e452d'
target=ROOT/'artifacts/java25-lwjgl343-console-success-0.12.json';assert not target.exists(),'Preserve the existing milestone'
out=output('java25-lwjgl343-012-evidence');snapshots=[]
for name in ['minecraft263-console-collection-latest.json','java25-lwjgl343-console-results-latest.json','java25-lwjgl343-build-v1.json',
    'java25-lwjgl343-package-v1.json','java25-lwjgl343-delivery-v1.json','lwjgl343-orbis-native-v1.json','libffi38-orbis-build-v1.json','lwjgl343-java-port-v1.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);snapshots.append(dict(original=bind(p),snapshot=bind(dest)))
c=json.loads((ROOT/'artifacts/minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[v for v in c['files'] if any(f'{prefix}-{run}-' in v['remote'] for prefix,run in [('j25',x['runId']),('sdl',x['sdlRunId'])])]
assert not c['errors'] and logs and all(v['stable'] and bind(v['local']['path'])==v['local'] for v in logs)
fault=next(v for v in logs if v['remote'].endswith('-fault.jsonl'));faults=[json.loads(v) for v in Path(fault['local']['path']).read_text().splitlines() if v]
assert [v['kind'] for v in faults]==[1,1]
report(target.name,dict(schema=1,status='physical_PS4_Java25_C1_LWJGL343_SDL3_Vulkan_selected_integration_passed',buildId=b['buildId'],
    runId=x['runId'],sdlRunId=x['sdlRunId'],archive=str(out),snapshots=snapshots,consoleLogs=logs,recordedJava=x['recordedJavaResult'],
    recordedSdl=x['recordedSdlResult'],userVisualConfirmation='COLORS then RETURNED HOME',criticalFaults=0,managedSignalObservations=2,
    javaVulkanDrawLoopVerified=False,fullJava25CompatibilityVerified=False,minecraftExecuted=False))
delivery=json.loads((ROOT/'artifacts/java25-lwjgl343-delivery-v1.json').read_text(encoding='utf8'))
export=dict(schema=1,verifiedOn='physical base PS4 firmware11.00',verificationDateUtc=datetime.now(timezone.utc).date().isoformat(),
    buildId=b['buildId'],appVersion='0.12',runId=x['runId'],sdlRunId=x['sdlRunId'],packageSha256=delivery['sha256'],
    java=x['recordedJavaResult'],sdl=x['recordedSdlResult'],managedSignalObservations=2,criticalFaults=0,
    rawLogs=[dict(name=Path(v['local']['path']).name,bytes=v['local']['bytes'],sha256=v['local']['sha256']) for v in logs],
    userConfirmedColorsAndHome=True,rawAccountStorageRead=False,
    limitation='Selected interoperability test; native drawing helper. Not a Java Vulkan draw loop, full class library, interactive SDL input/audio, or Minecraft26.3 gameplay.')
dest=ROOT/'docs/evidence/port-check-0.12.json';dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(export,indent=2)+'\n',encoding='utf8');print(dest)
