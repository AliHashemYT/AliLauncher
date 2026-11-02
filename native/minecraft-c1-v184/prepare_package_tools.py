from pathlib import Path
H=Path(__file__).parent;OLD=H.with_name('minecraft-c1-v183')
t=(OLD/'package_builder.py').read_text().replace('1.83','1.84').replace('v183','v184')
t=t.replace('minecraft-c1-build-1.84-v2.json','minecraft-c1-build-1.84-v7.json').replace('minecraft-c1-reference-1.84-v1.json','minecraft-c1-reference-1.84-v2.json')
start=t.index("purpose='");end=t.index("',sourceSession=",start)
t=t[:start]+"purpose='Guarded worker-owned mesh light/AO L1 and bounded sampled request/decode/mesh/upload/draw latency. Original miss methods and save algorithms retained. Same physical 2048MiB reservation, Xms1024MiB and four reported CPUs; native C1/GPU/audio/LAN unchanged. Isolated matching optimized/control snapshots. No physical speedup or unrestricted memory stability claim."+t[end:]
needle=" shutil.copyfile(sourceReport,stage/'sources/c1-development/linked-session.json')"
assert t.count(needle)==1
extra=['minecraft-c1-1.83-outcome-v1.json','minecraft-c1-1.83-preserved-v1.json','chunk-stream-profile-1.84-v1.json','chunk-stream-control-profile-1.84-v1.json','mesh-cache-reference-1.84-v5.json','chunk-stream-verifier-1.84-v5.json','chunk-stream-reference-1.84-v4.json','game-exact-target-reference-1.84-v2.json']
t=t.replace(needle," for name in "+repr(extra)+":shutil.copyfile(ROOT/'artifacts'/name,stage/'sources/c1-development'/name)\n"+needle)
(H/'package_builder.py').write_text(t)
(H/'run_package.py').write_text((OLD/'run_package.py').read_text())
for name in ['build.py','evidence.py','collect_v3.py','collect-all-v3.py','collect-klog.py','test_evidence.py']:
 t=(OLD/name).read_text().replace('1.83','1.84').replace('v183','v184').replace('build_fix_v2.py','build_package_v7.py')
 (H/name).write_text(t)
