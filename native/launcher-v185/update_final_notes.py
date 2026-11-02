from pathlib import Path
H=Path(__file__).parent;R=H.parents[1]
for p in [R/'docs/native-launcher-1.85.md',H/'README.md',H/'TEST-NOTES-DELIVERY.txt']:
 t=p.read_text().replace('native-launcher-build-1.85-v3.json','native-launcher-build-1.85-v4.json').replace('native-launcher-reference-1.85-v2.json','native-launcher-reference-1.85-v3.json').replace('/data/pkg/OrbisCraft-Launcher-1.85.pkg','/data/pkg/OrbisCraft-Launcher-1.85-final.pkg')
 if p.name=='README.md':
  t=t.replace('build_final.py →','build_fs_final.py →').replace('r3/store.cpp','r4/store.cpp').replace('verify_final.py →','verify_fs_final.py →').replace('package_builder.py + run_package.py → native-launcher-package-1.85-v1.json','package_fs_final.py + run_package_final.py → native-launcher-package-1.85-v2.json').replace('stage.py → native-launcher-delivery-1.85-v1.json','stage_final.py → native-launcher-delivery-1.85-v2.json')
 p.write_text(t)
p=R/'docs/native-launcher-1.85.md';t=p.read_text();t+='''

## Final filesystem audit correction

The plain 1.85 package is superseded; install only 1.85-final.pkg.
Inspection of the linked orbis-compat archive confirmed its lstat is an alias
to following stat. The final native frontend scopes a separate no-follow
adapter to launcher files only: it uses the directory-entry type to reject links,
accepts only regular files/directories, and fails closed on unknown type.
It never changes the global stat/lstat used by the working game.
Exact adapter fixtures prove links never reach following stat and unknown type
returns an explicit error. Physical directory replies still require console
testing. Target ABI is the public OpenOrbis dirent layout; no proprietary SDK
definition was introduced.

The corrected package has its own v2 validation/readback receipt, final native
build v4 and reference v3. The superseded package and first copied seed remain
preserved. The final upload does not reset or overwrite that copied seed.

Primary references for later integration: [OpenOrbis public SystemService API](https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain/blob/master/include/orbis/SystemService.h),
[Fabric Loader and Knot](https://wiki.fabricmc.net/documentation:fabric_loader),
[Controlify SDL/JNA bindings](https://github.com/isXander/libsdl4j-controlify),
and [Barlow SIL OFL](https://github.com/google/fonts/blob/main/ofl/barlow/OFL.txt).
These references are not hardware validation of this port.
'''
p.write_text(t)
for name in ['collect_v3.py','collect-launcher.py']:
 p=H/name;t=p.read_text().replace('native-launcher-delivery-1.85-v1.json','native-launcher-delivery-1.85-v2.json')
 if name=='collect_v3.py':t=t.replace("predicate=bind(Path(__file__).with_name('evidence.py'))","predicate=bind(Path(__file__).with_name('evidence_launcher.py')),basePredicate=bind(Path(__file__).with_name('evidence.py'))")
 p.write_text(t)
