"""Upload only a validated project package; preserve full FTP readback."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import hashlib,json,time,os
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-c1-delivery-1.82-v1.json';assert not target.exists()
 source=ROOT/'artifacts/minecraft-c1-package-1.82-v1.json';r=json.loads(source.read_text(encoding='utf-8'));assert r['status']=='private_c1_test_package_structurally_cryptographically_and_payload_validated'
 exact=json.loads((ROOT/'artifacts/game-exact-target-reference-1.82-v1.json').read_text());equivalence=json.loads((ROOT/'artifacts/heap2048-final-equivalence-1.82-v1.json').read_text());assert equivalence['build']==r['sourceSession'] and equivalence['exactHostReference']==bind(ROOT/'artifacts/game-exact-target-reference-1.82-v1.json');assert all(c['exitCode']==0 and bind(c['log']['path'])==c['log']for c in exact['commands'])
 package=Path(r['package']['path']);assert bind(package)==r['package'];out=Path('D:/PS4-Java-Builds/minecraft-c1-delivery-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 # Preserve newly authored source/artifacts. Earlier dependency/source inputs
 # remain bound by their existing immutable preservation index.
 directories=[ROOT/'native/minecraft-c1-v182',ROOT/'native/network-interface-v1',ROOT/'native/world-loading-v180',ROOT/'native/performance-v181']
 files={p.resolve() for folder in directories for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 files|={p.resolve() for pattern in ['minecraft-c1-*.json','c1-console-1.68-success-v1.json','chunk-profile-*.json','world-save-inventory-*.json','game-performance-reference-1.82-*.json','game-exact-target-reference-1.82-*.json','heap2048-*.json'] for p in (ROOT/'artifacts').glob(pattern)}
 files.add((ROOT/'docs/native-orbiscraft-1.82.md').resolve())
 rows=[bind(p) for p in sorted(files)];index=out/'preservation-index.json';index.write_text(json.dumps(dict(schema=1,files=rows,ancestorIndex='H:/JAVA PS4/artifacts/minecraft-c1-handoff-1.79-v1.json',scope='Additive new source and evidence; original dependency/source freeze remains unchanged.'),indent=2)+'\n',encoding='utf-8')
 remote='/data/pkg/PS4-Java-Minecraft-JIT-1.82.pkg';readback=out/'package-readback.pkg';deadline=time.monotonic()+600
 with FTP(timeout=45) as ftp:
  ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/pkg');names={Path(p).name for p in ftp.nlst()};assert Path(remote).name not in names,'Remote package exists; no overwrite'
  sent=0;next_upload=64*1024*1024
  def uploaded(block):
   nonlocal sent,next_upload
   sent+=len(block)
   if time.monotonic()>deadline:raise TimeoutError('Upload exceeded delivery bound')
   if sent>=next_upload:print(json.dumps(dict(uploadedBytes=sent,totalBytes=r['package']['bytes'])),flush=True);next_upload+=64*1024*1024
  with package.open('rb') as stream:ftp.storbinary('STOR '+remote,stream,65536,uploaded)
  print('Upload completed; verifying full readback',flush=True)
  assert ftp.size(remote)==r['package']['bytes']
  with readback.open('xb') as output:
   count=0;next_readback=64*1024*1024
   def block(b):
    nonlocal count,next_readback
    count+=len(b)
    if count>r['package']['bytes'] or time.monotonic()>deadline:raise ValueError('Readback bound')
    output.write(b)
    if count>=next_readback:print(json.dumps(dict(readbackBytes=count,totalBytes=r['package']['bytes'])),flush=True);next_readback+=64*1024*1024
   ftp.retrbinary('RETR '+remote,block,65536)
  preliminary_readback=bind(readback);assert preliminary_readback['sha256']==r['package']['sha256'] and preliminary_readback['bytes']==r['package']['bytes']
  # A new version-specific project setting only: safe720p startup after startup regression,
  # unchanged safe heap/CPU. Persistent display recovery protects later launches.
  import io
  config_remote='/data/ps4java/orbiscraft-1.82.ini'
  ftp.cwd('/data/ps4java');assert 'orbiscraft-1.82.ini' not in {Path(n).name for n in ftp.nlst()},'Existing config retained; do not overwrite'
  config=b'mode=gameplay\nheapMiB=2048\ninitialHeapMiB=1024\nprocessors=4\nwidth=1280\nheight=720\nfpsOverlay=1\n'
  ftp.storbinary('STOR '+config_remote,io.BytesIO(config));configuration=bytearray();ftp.retrbinary('RETR '+config_remote,configuration.extend);assert bytes(configuration)==config
  config_local=out/'orbiscraft-1.82.ini';config_local.write_bytes(config);config_row=bind(config_local)

 assert bind(package)==r['package'];rb=bind(readback);assert rb['bytes']==r['package']['bytes'] and rb['sha256']==r['package']['sha256']
 for row in rows:assert bind(row['path'])==row,'New input changed during transfer'
 result=dict(schema=1,status='actual_Minecraft_C1_package_uploaded_with_full_file_readback',appVersion='1.82',buildId=r['buildId'],packageReport=bind(source),package=r['package'],packageReadback=rb,remotePath=remote,endpoint='192.168.1.18:2121',preservationIndex=bind(index),fileCountPreserved=len(rows),transferVerified=True,consoleInstalled=False,consoleTested=False,standaloneC1TestedScopeVerifiedOnPs4=True,priorMinecraftC1ExecutionVerifiedOnPs4=True,minecraftC1ExecutionVerified=False,minecraftPerformanceImprovementMeasured=False,workingGameFilesChanged=False,consoleControlled=False,initialDisplayConfig=config_row,initialDisplayRemotePath=config_remote,requestedInitialFramebuffer=[1280,720],heapDefaultChanged=True,initialHeapDefaultChanged=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 for row in rows:
  if Path(row['path']).stat().st_mode&0o222:os.chmod(row['path'],0o444)
 os.chmod(index,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),remote=remote,sha256=rb['sha256'],bytes=rb['bytes'],frozen=len(rows))))
if __name__=='__main__':main()
