"""Fetch pinned, TLS-verified official Fabric binaries into a private build cache."""
from pathlib import Path
from datetime import datetime, timezone
import json, urllib.request, hashlib, zipfile, re
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
OUT=Path("H:/PS4-Java-Builds/fabric-1.86")/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
OUT.mkdir(parents=True)
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def fetch(url,path,maximum=32*1024*1024):
 assert url.startswith("https://")
 req=urllib.request.Request(url,headers={"User-Agent":"OrbisCraft/1.86 (native PS4 compatibility research)"})
 with urllib.request.urlopen(req,timeout=90) as response:
  assert response.url.startswith("https://")
  data=response.read(maximum+1)
 assert len(data)<=maximum
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);return data
profile_path=OUT/"fabric-profile.json"
profile=json.loads(fetch("https://meta.fabricmc.net/v2/versions/loader/1.20.1/0.16.14/profile/json",profile_path))
assert profile["mainClass"]=="net.fabricmc.loader.impl.launch.knot.KnotClient"
receipts=[]
for lib in profile["libraries"]:
 group,name,version=lib["name"].split(":")
 rel=f"{group.replace('.','/')}/{name}/{version}/{name}-{version}.jar"
 url=lib["url"].rstrip("/")+"/"+rel;path=OUT/"libraries"/rel
 data=fetch(url,path)
 algorithm="sha256" if lib.get("sha256") else "sha1"
 if lib.get(algorithm):expected=lib[algorithm]
 else:
  expected=fetch(url+"."+algorithm,path.with_suffix(path.suffix+"."+algorithm),512).decode().strip().split()[0]
 assert re.fullmatch("[0-9a-f]{"+str(64 if algorithm=="sha256" else 40)+"}",expected)
 assert hashlib.new(algorithm,data).hexdigest()==expected
 if lib.get("size"):assert len(data)==lib["size"]
 receipts.append(dict(coordinate=lib["name"],url=url,upstreamHashAlgorithm=algorithm,upstreamHash=expected,**bind(path)))
source=OUT/"fabric-loader-sources.jar"
fetch("https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.14/fabric-loader-0.16.14-sources.jar",source)
with zipfile.ZipFile(source) as z:
 for n in ["net/fabricmc/loader/impl/game/minecraft/MinecraftGameProvider.java","net/fabricmc/loader/impl/launch/knot/Knot.java","net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.java","net/fabricmc/loader/impl/game/GameProviderHelper.java"]:
  if n in z.namelist():
   p=OUT/"upstream-source"/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
target=ROOT/"artifacts/native-fabric-dependencies-1.86-v1.json";assert not target.exists()
target.write_text(json.dumps(dict(schema=1,minecraft="1.20.1",loader="0.16.14",profile=bind(profile_path),libraries=receipts,sources=bind(source),outputDirectory=str(OUT),tlsValidationBypassed=False,physicalPs4Tested=False,script=bind(__file__)),indent=2)+"\n")
print(target)
