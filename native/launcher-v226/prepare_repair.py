"""Reuse byte-identical delivered 225 bridges. Only the Forge stop helper changes in the launch JAR."""
from common import ROOT,bind
from pathlib import Path
import json

def load(p):return json.loads(Path(p).read_text(encoding="utf8"))
def save(name,data):
 p=ROOT/"artifacts"/name
 p.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
old=ROOT/"artifacts/launcher-legacy-payloads-2.25-v4.json";policy=load(old)
for row in policy["payloads"].values():assert bind(row["path"])==row
previous=ROOT/"artifacts/launcher-legacy-controller-2.25-v1.json";controller=load(previous)
for row in controller["sources"]:assert bind(row["path"])==row
controller["reusedExactPolicy"]=bind(previous)
save("launcher-legacy-controller-2.26-v1.json",controller)
policy["reusedExactPolicy"]=bind(old);policy["controllerPolicy"]=bind(ROOT/"artifacts/launcher-legacy-controller-2.26-v1.json")
save("launcher-legacy-payloads-2.26-v4.json",policy)
def relocate(x):
 if isinstance(x,dict):
  if set(x)=={"path","bytes","sha256"} and "launcher-v225" in x["path"]:
   q=Path(x["path"].replace("launcher-v225","launcher-v226"));assert q.read_bytes()==Path(x["path"]).read_bytes();return bind(q)
  return {k:relocate(v)for k,v in x.items()}
 return [relocate(v)for v in x]if isinstance(x,list)else x
for stem,revision in [("launcher-pipeline-plan","v4"),("launcher-headless-geometry","v1")]:
 original=ROOT/("artifacts/"+stem+"-2.25-"+revision+".json");data=load(original);data["reusedExactPolicy"]=bind(original)
 save(stem+"-2.26-"+revision+".json",relocate(data))
print("226 exact payload reuse policies prepared; no console data changed")
