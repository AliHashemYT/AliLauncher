from pathlib import Path
H=Path(__file__).parent
p=H/'r2/MeshLightCache.java';t=p.read_text()
assert 'private static String notice,warning;' not in t
t=t.replace(' public static void configure(){',' private static String notice,warning;\n public static void configure(){')
t=t.replace('System.out.println("MESH_CACHE_MODE config_read_failed_using_vanilla "+e.getClass().getSimpleName());','warning="MESH_CACHE_MODE config_read_failed_using_vanilla "+e.getClass().getSimpleName();')
lines=t.splitlines()
for i,line in enumerate(lines):
 if 'enabled=value.equals("tile");System.out.println(' in line:
  assert line.endswith(');');lines[i]=line.replace('System.out.println(','notice=')[:-2]+';'
t='\n'.join(lines)+'\n'
t=t.replace(" // Minecraft's packed BlockPos:",' public static void announce(){if(warning!=null)System.out.println(warning);if(notice!=null)System.out.println(notice);}\n // Minecraft\'s packed BlockPos:')
p.write_text(t)
p=H/'r2/RealMinecraftStart.java';t=p.read_text();line=next(l for l in t.splitlines() if 'System.out.println("STREAM_PROFILE selected ' in l);assert t.count(line)==1;t=t.replace(line,'')
needle='            System.setOut(output); System.setErr(output);';assert t.count(needle)==1;t=t.replace(needle,needle+'\n            MeshLightCache.announce();\n'+line);p.write_text(t)
t=(H/'build_release_v6.py').read_text().replace('minecraft-c1-build-1.84-v6.json','minecraft-c1-build-1.84-v7.json').replace('configProfile=bind(profilepath),','controlProfile=bind(ROOT/"artifacts/chunk-stream-control-profile-1.84-v1.json"),configProfile=bind(profilepath),');(H/'build_package_v7.py').write_text(t)
for name in ['release_final_verify_mesh_v2.py','release_final_verify_candidate_v2.py','release_final_verify_pipeline.py']:
 t=(H/name).read_text().replace('minecraft-c1-build-1.84-v6.json','minecraft-c1-build-1.84-v7.json').replace('mesh-cache-reference-1.84-v4.json','mesh-cache-reference-1.84-v5.json').replace('chunk-stream-verifier-1.84-v4.json','chunk-stream-verifier-1.84-v5.json').replace('chunk-stream-reference-1.84-v3.json','chunk-stream-reference-1.84-v4.json');(H/('package_'+name)).write_text(t)
