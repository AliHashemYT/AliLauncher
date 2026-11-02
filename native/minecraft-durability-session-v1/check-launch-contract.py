"""Early recipe check only; never assert that an unfinished package is valid."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'native/gpu/window-delivery-v161/stage.py';spec=importlib.util.spec_from_file_location('launch_gate_draft',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=json.loads((ROOT/'artifacts/gpu-java-package-1.60.json').read_text());s=json.loads((ROOT/'artifacts/gpu-java-window-build-1.61.json').read_text())
report=dict(old,sessionReport=m.binding(ROOT/'artifacts/gpu-java-window-build-1.61.json'),sourceExecutable=s['executable'])
for key in s:
 if key.startswith('durability'):report[key]=s[key]
report['runtimePayloads']=dict(old['runtimePayloads'])
report['runtimePayloads']['runtime/ps4-durability-probe.jar']={'originalCompiledBinding':s['durabilityPayloads']['runtime/ps4-durability-probe.jar']}
proof={};rows={};m.launch_gate(report,proof,rows)
print(json.dumps(dict(status='launch_contract_recipe_only_passed',packageValidated=False,ftpUsed=False,hardwareEvidence=False,bindingsExamined=len(rows))))
