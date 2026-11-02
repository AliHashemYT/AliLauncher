from pathlib import Path
HERE=Path(__file__).parent
t=(HERE/'build_streaming_v2.py').read_text().replace('minecraft-c1-build-1.84-v2.json','minecraft-c1-build-1.84-v3.json');(HERE/'build_streaming_v3.py').write_text(t)
for name in ['verify_mesh','verify_candidate']:
 t=(HERE/(name+'.py')).read_text().replace('minecraft-c1-build-1.84-v1.json','minecraft-c1-build-1.84-v3.json')
 if name=='verify_mesh':
  t=t.replace('mesh-cache-reference-1.84-v1.json','mesh-cache-reference-1.84-v2.json')
  t=t.replace(' def run(c,label):',' env=dict(os.environ)\n for name in ["_JAVA_OPTIONS","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","CLASSPATH"]:env.pop(name,None)\n def run(c,label):')
  t=t.replace('subprocess.run(c,capture_output=True','subprocess.run(c,env=env,capture_output=True')
 else:t=t.replace('chunk-stream-verifier-1.84-v1.json','chunk-stream-verifier-1.84-v2.json')
 (HERE/(name+'_v2.py')).write_text(t)
