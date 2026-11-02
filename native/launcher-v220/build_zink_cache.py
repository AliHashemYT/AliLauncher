"""Reuse the immutable native archive delivered in 2.07; no driver change in 2.20."""
import json
from common import ROOT,bind
path=ROOT/'artifacts/launcher-zink-cache-2.07-v1.json'
policy=json.loads(path.read_text())
assert bind(policy['archive']['path'])==policy['archive']
assert policy['originalObjectReproducedByteIdentically'] and policy['changedMembers']==['zink_bo.c.o']
print('Reusing delivered 2.07 native archive unchanged: '+policy['archive']['path'])
