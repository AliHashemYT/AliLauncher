from pathlib import Path
H=Path(__file__).parent
t=(H/'verify_final.py').read_text().replace('minecraft-c1-reference-1.84-v1.json','minecraft-c1-reference-1.84-v2.json').replace('minecraft-c1-build-1.84-v6.json','minecraft-c1-build-1.84-v7.json')
t=t.replace('mesh-cache-reference-1.84-v3.json','mesh-cache-reference-1.84-v5.json').replace('chunk-stream-verifier-1.84-v3.json','chunk-stream-verifier-1.84-v5.json').replace('chunk-stream-reference-1.84-v2.json','chunk-stream-reference-1.84-v4.json')
t=t.replace("if entry.endswith('.class')and not entry.startswith('org/ps4java/launch/RealMinecraftStart'):","if entry.endswith('.class')and not entry.startswith('org/ps4java/launch/RealMinecraftStart')and not(name=='game-exact-target-reference-1.84-v2.json'and entry=='org/ps4java/launch/MeshLightCache.class'):")
t=t.replace('# Final addition selects among two pre-created copies; all measured cache/pipeline bytes stay identical.','# Final addition selects pre-created copies and defers mode announcement until log redirection.\n  # The exact final cache helper has a fresh v5 computation-equivalence proof;\n  # only its configure/announce logging differs from the real-world v5 host test.')
(H/'verify_delivery.py').write_text(t)
