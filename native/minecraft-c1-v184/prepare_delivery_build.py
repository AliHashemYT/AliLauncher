from pathlib import Path
HERE=Path(__file__).parent;p=HERE/'r2/ChunkPipeline.java';t=p.read_text()
a=r'+",\"firstDraws\":"+draws'
b=r'+",\"trackedFirstBufferDrawCalls\":"+draws+",\"firstDeliveredColumnDraws\":"+deliveredDraws+",\"queuedVertexPayloadBytes\":"+queuedVertexBytes+",\"queuedIndexPayloadBytes\":"+queuedIndexBytes+",\"uploadedVertexPayloadBytes\":"+uploadedVertexBytes+",\"uploadedIndexPayloadBytes\":"+uploadedIndexBytes+",\"unknownPayloads\":"+unknownPayloads'
assert t.count(a)==1;t=t.replace(a,b);p.write_text(t)
t=(HERE/'build_streaming_final_v4.py').read_text().replace('minecraft-c1-build-1.84-v4.json','minecraft-c1-build-1.84-v5.json');(HERE/'build_delivery_v5.py').write_text(t)
for name in ['verify_mesh_v2.py','verify_candidate_v2.py','verify_pipeline.py']:
 t=(HERE/name).read_text().replace('minecraft-c1-build-1.84-v3.json','minecraft-c1-build-1.84-v5.json')
 t=t.replace('mesh-cache-reference-1.84-v2.json','mesh-cache-reference-1.84-v3.json').replace('chunk-stream-verifier-1.84-v2.json','chunk-stream-verifier-1.84-v3.json').replace('chunk-stream-reference-1.84-v1.json','chunk-stream-reference-1.84-v2.json')
 (HERE/('final_'+name)).write_text(t)
