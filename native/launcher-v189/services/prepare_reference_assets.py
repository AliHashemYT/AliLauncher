"""Private PC-only fixture preparation; no game launch or ownership assertion."""
from pathlib import Path
import json,hashlib,shutil,urllib.request,concurrent.futures,time
partial=Path('H:/PS4-Java-Builds/launcher-integration-1.87/run-20261023T065120620436Z/official-install-state/shared/assets')
original=Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/assets')
target=Path('H:/PS4-Java-Builds/launcher-official-fixtures-1.87/assets');target.mkdir(parents=True,exist_ok=True)
index=partial/'indexes/5.json';entries={a['hash']:a['size']for a in json.loads(index.read_text())['objects'].values()};(target/'indexes').mkdir(exist_ok=True);shutil.copyfile(index,target/'indexes/5.json')
def valid(path,sha,size):return path.is_file() and path.stat().st_size==size and hashlib.file_digest(path.open('rb'),'sha1').hexdigest()==sha
missing=[];reused=0;start=time.monotonic()
for sha,size in entries.items():
 rel=Path('objects')/sha[:2]/sha;dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True)
 if valid(dest,sha,size):reused+=1;continue
 source=next((root/rel for root in [partial,original] if valid(root/rel,sha,size)),None)
 if source is not None:shutil.copyfile(source,dest);reused+=1
 else:missing.append((sha,size,dest))
print('Verified retained assets',reused,'missing',len(missing),flush=True)
def fetch(row):
 sha,size,dest=row;url='https://resources.download.minecraft.net/'+sha[:2]+'/'+sha
 for attempt in range(3):
  try:
   with urllib.request.urlopen(url,timeout=25)as response:data=response.read(size+1)
   assert len(data)==size and hashlib.sha1(data).hexdigest()==sha
   with dest.open('xb')as file:file.write(data)
   return sha
  except Exception:
   if attempt==2:raise
   time.sleep(1)
with concurrent.futures.ThreadPoolExecutor(max_workers=8)as pool:
 for n,_ in enumerate(pool.map(fetch,missing),1):
  if n%100==0:print('Downloaded and hash-verified',n,'/',len(missing),flush=True)
report=dict(pcFixtureOnly=True,publicOfficialAssetUrls=True,gameLaunched=False,ownershipBypassed=False,hashes=len(entries),reused=reused,downloaded=len(missing),seconds=time.monotonic()-start,assetIndexSha256=hashlib.sha256(index.read_bytes()).hexdigest())
(target.parent/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(target.parent/'receipt.json')
