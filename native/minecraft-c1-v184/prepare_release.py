from pathlib import Path
HERE=Path(__file__).parent;p=HERE/'r2/RealMinecraftStart.java';t=p.read_text()
needle='        Path game = Path.of(required(p, "gameDir")).toRealPath();';assert t.count(needle)==1
t=t.replace(needle,'        MeshLightCache.configure();\n        Path game = StreamProfile.select(required(p, "gameDir"),MeshLightCache.enabled);\n        System.out.println("STREAM_PROFILE selected "+game+" cache="+(MeshLightCache.enabled?"tile":"vanilla")+" existing_saves_not_overwritten");')
assert t.count('            MeshLightCache.configure();')==1;t=t.replace('            MeshLightCache.configure();','')
p.write_text(t)
t=(HERE/'build_delivery_v5.py').read_text().replace('minecraft-c1-build-1.84-v5.json','minecraft-c1-build-1.84-v6.json');(HERE/'build_release_v6.py').write_text(t)
for name in ['final_verify_mesh_v2.py','final_verify_candidate_v2.py','final_verify_pipeline.py']:
 t=(HERE/name).read_text().replace('minecraft-c1-build-1.84-v5.json','minecraft-c1-build-1.84-v6.json')
 t=t.replace('mesh-cache-reference-1.84-v3.json','mesh-cache-reference-1.84-v4.json').replace('chunk-stream-verifier-1.84-v3.json','chunk-stream-verifier-1.84-v4.json').replace('chunk-stream-reference-1.84-v2.json','chunk-stream-reference-1.84-v3.json')
 (HERE/('release_'+name)).write_text(t)
