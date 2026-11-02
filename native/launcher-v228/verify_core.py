"""Deprecated core fixture: use verify_ui.py for the current FO49 store and native actions."""
from common import ROOT,bind
import json
p=ROOT/"artifacts/launcher-core-actions-reference-2.27-v8.json"
r=json.loads(p.read_text());assert all(c["exitCode"]==0 for c in r["commands"])
print("Current core/UI evidence: "+str(p))
