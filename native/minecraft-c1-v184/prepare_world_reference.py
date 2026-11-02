from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
t=(ROOT/'native/minecraft-c1-v182/reference_exact.py').read_text()
t=t.replace("here=root/'native/minecraft-c1-v182'","here=root/'native/minecraft-c1-v184'")
t=t.replace('minecraft-c1-build-1.82-v5.json','minecraft-c1-build-1.84-v3.json').replace('game-performance-exact-1.82','game-performance-exact-1.84').replace('game-exact-target-reference-1.82-v1.json','game-exact-target-reference-1.84-v1.json')
t=t.replace("'GameplayPatches','TransitionHooks'","'GameplayPatches','TransitionHooks','MeshLightCache','MeshPatches','ChunkPipeline','ChunkTraceBuffer','PipelinePatches'")
(HERE/'reference_world.py').write_text(t)
