"""Prepare a new revision of the checked private packaging/upload workflow."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
text=(ROOT/'native/c1-session-v166/package.py').read_text(encoding='utf-8').replace('1.66','1.67')
text=text.replace("'c1-policy-reference-1.67-v1.json'","'c1-policy-reference-1.66-v1.json'")
text=text.replace("'hotspot-c1-validation-v6.json'","'hotspot-c1-validation-v7.json'")
text=text.replace("purpose='Bounded standalone HotSpot C1 validation; no Minecraft/world startup.'","purpose='Bundled C1 compiled semantics, object/GC roots, exceptions, worker/safepoints and same-VM interpreter benchmark; no Minecraft/world startup.'")
text=text.replace('requiredC1Result=7,requiredNativeMethodStatus=31','expandedSuiteReference=bind(ROOT/\'artifacts/hotspot-c1-validation-v7.json\'),requiredNativeMethodStatus=31')
text=text.replace('Standalone performance prerequisite, not Minecraft.','Expanded compiled-code/GC/threads correctness prerequisite, not Minecraft.')
text=text.replace('Required target7','Required dedicated expanded-suite records')
anchor=" shutil.copyfile(sourceReport,stage/'sources/c1-development/linked-session.json')"
addition=anchor+'''
 # The unchanged VM archive and output-hook object are consumed from 1.66.
 # Preserve their exact generated sources alongside the new harness sources.
 oldSessionPath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json'
 oldSession=json.loads(oldSessionPath.read_text(encoding='utf-8'))
 carried=stage/'sources/c1-development/consumed-c1-v166';carried.mkdir(parents=True)
 for row in [oldSession['primitivesSource']]+[r for r in oldSession['sources'] if Path(r['path']).name=='vm_output.cpp']:
  path=checked(row);shutil.copyfile(path,carried/path.name)
 shutil.copyfile(oldSessionPath,carried/'linked-source-receipt.json')
'''
assert text.count(anchor)==1;text=text.replace(anchor,addition)
target=HERE/'package.py';assert not target.exists();target.write_text(text,encoding='utf-8')
for name in ['package-with-runtime.py','stage.py']:
 text=(ROOT/'native/c1-session-v166'/name).read_text(encoding='utf-8').replace('1.66','1.67').replace('v166','v167')
 target=HERE/name;assert not target.exists();target.write_text(text,encoding='utf-8')
print('Prepared new 1.67 packaging and upload workflows')
