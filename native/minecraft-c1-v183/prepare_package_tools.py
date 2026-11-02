"""Adapt the validated packaging procedure; retain historical evidence references."""
from common import ROOT,HERE
t=(ROOT/'native/minecraft-c1-v182/package.py').read_text()
t=t.replace('1.82','1.83').replace('v182','v183')
t=t.replace('minecraft-c1-build-1.83-v6.json','minecraft-c1-build-1.83-v2.json').replace('minecraft-c1-reference-1.83-v4.json','minecraft-c1-reference-1.83-v1.json')
for name in ['heap2048-reference-1.83-v2.json','heap2048-cardtable-reuse-1.83-v1.json','heap2048-profile-1.83-v1.json','heap2048-final-equivalence-1.83-v1.json','pc-reference-log-isolation-correction-1.83-v1.json','game-exact-target-reference-1.83-v1.json']:
 t=t.replace(name,name.replace('1.83','1.82'))
needle="for name in ['heap2048-reference-1.82-v2.json'"
assert needle in t
t=t.replace(needle,"for name in ['minecraft-c1-1.82-outcome-v1.json','minecraft-c1-reference-1.83-v1.json','heap2048-reference-1.82-v2.json'")
t=t.replace("purpose='Controlled exact-Xmx2048m experiment", "purpose='Confirmed1.82 profile path and config-hash mismatch repaired using one shared header; same controlled exact-Xmx2048m experiment")
p=HERE/'package_builder.py';assert not p.exists();p.write_text(t,encoding='utf-8')
p=HERE/'run_package.py';assert not p.exists();p.write_text((HERE/'package-with-runtime.py').read_text().replace("with_name('package.py')","with_name('package_builder.py')"),encoding='utf-8')
print('Prepared current package_builder.py and run_package.py')
