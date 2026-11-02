from common import ROOT,bind
import json
p=ROOT/"artifacts/launcher-gpu-placement-2.09-v2.json"
r=json.loads(p.read_text());assert bind(r["archive"]["path"])==r["archive"]
print("Retaining the delivered 2.09 native driver unchanged")
