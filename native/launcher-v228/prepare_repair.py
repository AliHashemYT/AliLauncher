"""Validate retained227 input policies. Never overwrite a published/frozen receipt."""
from common import ROOT,bind
import json
names=["launcher-legacy-payloads-2.27-v8.json","launcher-legacy-controller-2.27-v1.json","launcher-pipeline-plan-2.27-v8.json","launcher-headless-geometry-2.27-v1.json"]
for name in names:
 p=ROOT/"artifacts"/name
 if not p.is_file():raise FileNotFoundError("Restore the hash-bound project artifact dependency before building: "+str(p))
 d=json.loads(p.read_text(encoding="utf8"))
 for r in d.get("payloads",{}).values():assert bind(r["path"])==r
 for r in d.get("sources",[]):assert bind(r["path"])==r
print("227 retained policy inputs verified; no receipt or console data changed")
