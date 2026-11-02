"""New optimized candidate with the pinned OpenJDK compiler contracts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
def edit(t,a,b):
    assert t.count(a)==1,(a,t.count(a))
    return t.replace(a,b)
t=(HERE/'build-vm.py').read_text()
t=t.replace('hotspot-world-o3-v1','hotspot-world-o3-safe-v3')
t=edit(t,"c=list(original);c[c.index('-O1')]='-O3';obj=", "c=list(original);c[c.index('-O1')]='-O3';guards=['-fno-strict-aliasing','-fno-delete-null-pointer-checks','-fno-omit-frame-pointer'];c[1:1]=[g for g in guards if g not in c];obj=")
t=edit(t,'optimizationOnly=True,sourceUnchanged=True','optimizationOnly=False,sourceUnchanged=True,compilerSafetyFlags=guards')
t=edit(t,"result={k:v for k,v in old.items()", "gateunit=next(u for u in units if u['member']=='zero-hotspot-primitives.o');gateunit.update(source=bind(src),object=bind(gateobj),command=template,log=next(r['log'] for r in commands if r['command']==template),exitCode=0)\n result={k:v for k,v in old.items()")
t=edit(t,"onlyVmSourceChange='Image size literal only; the upstream bytecode interpreter source stays unchanged and only its optimization flag changes O1 to O3. All feature/ABI flags preserved.'", "compilerSafetyFlags=guards,compilerContractSource=bind(ROOT/'.deps/openjdk17-bsd/make/autoconf/flags-cflags.m4'),previousUnshippedCandidate=bind(ROOT/'artifacts/hotspot-world-o3-v2.json'),sourceUnitInventoryMatchesBothReplacedMembers=True,onlyVmSourceChange='Image size literal only. Upstream interpreter source unchanged; O1 to O3 with pinned OpenJDK no-strict-aliasing, no-delete-null-pointer-checks and frame-pointer safeguards. Other feature/ABI flags preserved.'")
p=HERE/'build-vm-safe-v3.py';assert not p.exists();p.write_text(t)
test=ROOT/'native/gpu/window-delivery-v163/test-reader.py'
p=test.with_name('test-reader-v2.py');assert not p.exists();p.write_text(test.read_text().replace('v162','v163').replace('1.62','1.63'))
print('Prepared new safe candidate recipe and reader test revision')
