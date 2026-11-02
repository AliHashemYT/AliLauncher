from pathlib import Path
HERE=Path(__file__).parent;t=(HERE/'reference_world.py').read_text()
t=t.replace('minecraft-c1-build-1.84-v3.json','minecraft-c1-build-1.84-v5.json').replace('game-exact-target-reference-1.84-v1.json','game-exact-target-reference-1.84-v2.json')
needle="c=list(next(x['command']for x in r['commands']if 'WorldHostDriver'"
at=t.index(needle)
extra="""pcclasses=out/'pc-observer-classes';run([root/'.deps/jdk-17.0.16+8/bin/javac.exe','-cp',jar,'-d',pcclasses,here/'PcStreamObserverAgentReference.java'],'compile-pc-observer-agent')
manifest=out/'pc-observer.mf';manifest.write_text('Manifest-Version: 1.0\\nPremain-Class: org.ps4java.launch.PcStreamObserverAgentReference\\nClass-Path: exact-target-agent.jar\\n\\n')
pcagent=out/'pc-observer.jar';run([root/'.deps/jdk-17.0.16+8/bin/jar.exe','--create','--file',pcagent,'--manifest',manifest,'-C',pcclasses,'.'],'package-pc-observer-agent')
"""
t=t[:at]+extra+t[at:]
needle=";run(c,'exact-target-saved-world-and-normal-save-exit'"
assert t.count(needle)==1
t=t.replace(needle,";insert=max(i for i,x in enumerate(c)if x.startswith('-javaagent:'))+1;c.insert(insert,'-javaagent:'+str(pcagent));run(c,'exact-target-saved-world-and-normal-save-exit'")
needle=";assert'All dimensions are saved'in text"
assert t.count(needle)==1
t=t.replace(needle,needle+"\nstream=[json.loads(line.split('CHUNK_STREAM_META ',1)[1])for line in text.splitlines()if 'CHUNK_STREAM_META {'in line];assert stream and all(row['observerErrors']==0 for row in stream);assert any(row['trackedColumns']>0 for row in stream);assert 'minecraft:overworld'in text\n")
(HERE/'reference_world_final.py').write_text(t)
