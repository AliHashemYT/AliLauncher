"""Early recipe check only: no unfinished-package or hardware validity claim."""
from pathlib import Path
import importlib.util
import json

ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'native/gpu/window-delivery-v162/stage.py'
spec=importlib.util.spec_from_file_location('interactive_launch_recipe_check',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old=json.loads((ROOT/'artifacts/gpu-java-package-1.61.json').read_text())
s=json.loads((ROOT/'artifacts/gpu-java-window-build-1.62.json').read_text())
report=dict(old,sessionReport=m.binding(ROOT/'artifacts/gpu-java-window-build-1.62.json'),sourceExecutable=s['executable'])
for key in m.packager.MINECRAFT_FIELDS:
    report[key]=s[key]
report['runtimePayloads']=dict(old['runtimePayloads'])
report['runtimePayloads']['runtime/ps4-real-minecraft-launch.jar']={'originalCompiledBinding':s['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']}
proof={};rows={};m.launch_gate(report,proof,rows)
print(json.dumps(dict(status='interactive_launch_contract_recipe_only_passed',packageValidated=False,ftpUsed=False,hardwareEvidence=False,bindingsExamined=len(rows))),flush=True)
