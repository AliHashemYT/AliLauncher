"""AliLauncher by AliHashemYT: one FTP session, unique file, whole readback."""
import sys,pathlib
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import *
b=json.loads((ROOT/'artifacts/java25-lwjgl343-build-v013.json').read_text(encoding='utf8'))
assert b['sourceContext']['revisionSourcesTracked'] and not b['sourceContext']['trackedWorktreeDirty']
assert b['sourceContext']['sourceBranch']=='experimental/java25'
for row in b['sources']:assert bind(row['path'])==row,'Candidate source changed after build'
text=(P.parent/'deliver_java25_lwjgl.py').read_text(encoding='utf8')
for a,b in [('java25-lwjgl343-package-v1.json','java25-lwjgl343-package-v013.json'),('java25-lwjgl343-delivery-v1.json','java25-lwjgl343-delivery-v013.json'),('0.12','0.13')]:
    assert a in text,a
    text=text.replace(a,b)
exec(compile(text,str(P.parent/'deliver_java25_lwjgl.py')+'[v013]','exec'),globals())
deliveryPath=ROOT/'artifacts/java25-lwjgl343-delivery-v013.json'
d=json.loads(deliveryPath.read_text(encoding='utf8'));d.update(sourceCommit=b['sourceContext']['sourceCommit'],sourceBranch=b['sourceContext']['sourceBranch'],
    knownLimitations=['physical_0.13_pending','not_Minecraft','inherits_private_local_build_inputs','ShaderC_SPVC_VMA_not_ported','full_Java25_module_closure_not_proven'])
deliveryPath.write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
Path(r['outputDirectory'],'delivery.json').write_text(json.dumps(d,indent=2)+'\n',encoding='utf8')
