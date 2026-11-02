from common import ROOT,HERE,bind
import json
p=ROOT/"artifacts/launcher-pipeline-plan-2.09-v2.json"
r=json.loads(p.read_text())
for k,n in [("plan","PipelinePlans.java"),("observer","ChunkTimings.java")]:
 assert (HERE/"fabric"/n).read_bytes()==(ROOT/"native/launcher-v209/fabric"/n).read_bytes()
print("Retained physical209 timing plan unchanged; new binding in launcher-pipeline-plan-2.11-v2.json")
