"""Compose unchanged full-package validation with an explicit final-delta gate."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'native/gpu/window-delivery-v163';old=ROOT/'native/gpu/window-delivery-v162'
t=(old/'stage.py').read_text();a=t.index('def launch_gate(');b=t.index('def validation_checkpoint(',a)
t=t[:a]+"def launch_gate(report,proof,rows):\n    gate=load('world163_exact_delta_gate',HERE/'launch_gate.py')\n    gate.check(report,proof,rows,base)\n\n\n"+t[b:]
t=t.replace('1.62','1.63').replace('v162','v163').replace('4431','4433').replace('gpu-java-package-1.63.json','gpu-java-package-1.63-v2.json').replace("HERE/'package.py'","HERE/'package-v2.py'").replace("HERE/'record-v2.py'","HERE/'record.py'").replace("HERE/'freeze_161.py'","HERE/'freeze_162.py'").replace('native-minecraft-interactive-1.63-build.md','native-minecraft-world-1.63-build.md')
needle="    require(len(runtime_targets)==65 and set(report['runtimePayloads'])==runtime_targets"
assert t.count(needle)==1
t=t.replace(needle,"    require(set(report['worldIoPayloads'])=={'runtime/ps4-world-storage-probe.jar'} and not runtime_targets&set(report['worldIoPayloads']),'World storage runtime overlap/count')\n    runtime_targets.update(report['worldIoPayloads'])\n    require(len(runtime_targets)==66 and set(report['runtimePayloads'])==runtime_targets")
t=t.replace('Exact sixty-five Java runtime payloads required','Exact sixty-six Java runtime payloads required')
p=HERE/'stage.py';assert not p.exists();p.write_text(t)
t=(old/'freeze_161.py').read_text().replace('Reuse hash-verified immutable1.61 copies; freeze every new1.62 input.','Reuse hash-verified immutable1.62 copies; freeze every new1.63 input.').replace('gpu-window-delivery-1.61.json','gpu-window-delivery-1.62.json').replace("prior['appVersion']=='1.61'","prior['appVersion']=='1.62'")
p=HERE/'freeze_162.py';assert not p.exists();p.write_text(t)
print('Prepared stage and immutable-copy revision')
