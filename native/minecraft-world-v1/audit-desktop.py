"""Read-only reference graph. Host jmods select sources; no host class copies."""
from pathlib import Path
import importlib.util,json,zipfile,collections
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('class_pool',ROOT/'native/minecraft-entry-audit-v1/audit.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
image=json.loads((ROOT/'artifacts/java-minecraft-text-image-v2.json').read_text());available=set()
for row in image['moduleArchives'].values():
 with zipfile.ZipFile(row['path']) as z:available.update(n[8:-6] for n in z.namelist() if n.startswith('classes/') and n.endswith('.class'))
with zipfile.ZipFile(ROOT/'.deps/jdk-17.0.16+8/jmods/java.desktop.jmod') as z:desktop={n[8:-6]:z.read(n) for n in z.namelist() if n.startswith('classes/') and n.endswith('.class')}
roots=collections.defaultdict(list)
with zipfile.ZipFile(ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar') as z:
 for n in z.namelist():
  if not n.endswith('.class'):continue
  name,refs,methods=m.pool(z.read(n))
  for ref in refs:
   if ref in desktop and ref not in available:roots[ref].append(name)
pending=list(roots);closure=set();native=[];outside=set()
while pending:
 n=pending.pop()
 if n in closure or n in available:continue
 closure.add(n);_,refs,methods=m.pool(desktop[n])
 for ref in refs:
  if ref in desktop and ref not in available:pending.append(ref)
  elif ref not in available:outside.add(ref)
print(json.dumps(dict(directMissing={k:v[:10] for k,v in sorted(roots.items())},desktopClosureCount=len(closure),outsideModules=sorted(outside)),indent=2))
