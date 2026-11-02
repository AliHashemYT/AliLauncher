"""Read-only project save backup and separate, hash-bound session inventory."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import hashlib,json,time
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-c1-1.75-history-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.75-history')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 sessions=[]
 for p in sorted(Path('D:/PS4-Java-Builds/minecraft-c1-console-1.75').glob('run-20261022T1348*/receipt.json')):
  r=json.loads(p.read_text(encoding='utf-8'));assert not r['collectionErrors']and all(x['stable']for x in r['snapshots']);sessions.append(dict(runId=r['runId'],receipt=bind(p),worldObserved=r['worldAndPlayerObserved']))
 assert len(sessions)>=1
 remote='/data/ps4java/performance-worlds/pregen-20261021t173123966252z';files=[];total=0;deadline=time.monotonic()+600
 with FTP(timeout=30)as f:
  f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I')
  def walk(path,relative):
   nonlocal total
   assert len(relative.parts)<16 and time.monotonic()<deadline and len(files)<20000
   f.cwd(path);listing=[];f.retrlines('LIST',listing.append)
   entries=[]
   for line in listing:
    parts=line.split(None,8);assert len(parts)==9 and parts[0][0]in ('d','-'),line
    entries.append((parts[8],parts[0][0]=='d'))
   for name,directory in entries:
    if name in ('.','..'):continue
    assert name not in ('.','..')and '/'not in name and '\\'not in name
    full=path+'/'+name;local=out/'profile'/relative/name
    if directory:walk(full,relative/name)
    else:
     before=f.sendcmd('MDTM '+full);size=f.size(full);assert size is not None and total+size<2*1024**3
     local.parent.mkdir(parents=True,exist_ok=True)
     with local.open('xb')as stream:
      def block(data):
       nonlocal total
       total+=len(data);assert total<2*1024**3 and time.monotonic()<deadline;stream.write(data)
      f.retrbinary('RETR '+full,block,65536)
     after=f.sendcmd('MDTM '+full);assert before==after and local.stat().st_size==size
     files.append(dict(remote=full,mdtm=after,local=bind(local)))
  # Back up profile config/options, all current saves and crash reports. Assets
  # and libraries are already hash-preserved elsewhere and are not copied here.
  for path,relative in [(remote+'/game/logs',Path('game/logs'))]:
   try:f.cwd(path)
   except error_perm:continue
   walk(path,relative)
  for name in ('options.txt',):
   full=remote+'/game/'+name
   try:
    size=f.size(full)
   except error_perm:continue
   local=out/'profile/game'/name;local.parent.mkdir(parents=True,exist_ok=True)
   with local.open('xb') as stream:f.retrbinary('RETR '+full,stream.write)
   files.append(dict(remote=full,local=bind(local)))
   config='/data/ps4java/orbiscraft-1.75.ini'
  try:
   config_size=f.size(config)
   assert config_size is not None and config_size<=4096
   local=out/'orbiscraft-1.75.ini'
   with local.open('xb')as stream:f.retrbinary('RETR '+config,stream.write)
   files.append(dict(remote=config,local=bind(local)))
  except error_perm:pass
 result=dict(schema=1,status='available_console_runs_and_read_only_save_snapshot_preserved',sessions=sessions,backupFiles=files,backupBytes=total,remoteProfile=remote,remoteWrites=False,consistentFilesystemSnapshotGuaranteed=False,scope='Each file has stable size/MDTM during transfer; a non-atomic FTP copy cannot guarantee a cross-file transactional save snapshot.',builder=bind(__file__))
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),sessions=len(sessions),backupFiles=len(files),backupBytes=total)))
if __name__=='__main__':main()
