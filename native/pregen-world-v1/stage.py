"""Root-callable, opt-in one-connection staging into an unused profile only."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import argparse,hashlib,json,re,time
from world_check_v2 import binding
ROOT=Path(__file__).resolve().parents[2]
def validate(report):
 assert report['status']=='immutable_legitimate_saved_demo_world_control_ready' and report['originalClientUnmodified'] and report['demoRestrictionsPreserved'] and not report['consoleTested']
 root=PurePosixPath(report['remoteRoot']);assert str(root).startswith('/data/ps4java/performance-worlds/') and root.parent==PurePosixPath('/data/ps4java/performance-worlds') and re.fullmatch(r'pregen-[0-9]{8}t[0-9]{12}z',root.name)
 local=Path(report['outputDirectory']).resolve();seen=set();total=0
 for row in report['files']:
  relative=row['relative'];p=PurePosixPath(relative);assert relative and not p.is_absolute() and '\\' not in relative and ':' not in relative and not any(x in ('','.','..') for x in relative.split('/')) and p.name!='session.lock'
  assert relative not in seen;seen.add(relative);assert row['remote']==str(root/p)
  file=Path(row['local']['path']).resolve();assert file.is_relative_to(local) and binding(file)==row['local'] and file.stat().st_size<=128*1024*1024;total+=row['local']['bytes']
 assert len(seen)==report['fileCount'] and total==report['totalBytes'] and total<=128*1024*1024 and {'game/options.txt','launch.properties','game/saves/Demo_World/level.dat'}<=seen
 return str(root)
def transfer(ftp,report,journal,deadline):
 remote=validate(report);ftp.voidcmd('TYPE I');ftp.cwd('/data/ps4java')
 names={PurePosixPath(n).name for n in ftp.nlst()}
 if 'performance-worlds' not in names:ftp.mkd('/data/ps4java/performance-worlds')
 ftp.cwd('/data/ps4java/performance-worlds');assert PurePosixPath(remote).name not in {PurePosixPath(n).name for n in ftp.nlst()},'Profile already exists; no overwrite/retry'
 ftp.mkd(remote);created={remote};records=[]
 for row in report['files']:
  if time.monotonic()>deadline:raise TimeoutError('Staging deadline')
  destination=PurePosixPath(row['remote']);parents=[];p=destination.parent
  while str(p) not in created:
   assert str(p).startswith(remote+'/');parents.append(str(p));p=p.parent
  for p in reversed(parents):ftp.mkd(p);created.add(p)
  ftp.cwd(str(destination.parent));assert destination.name not in {PurePosixPath(n).name for n in ftp.nlst()},'No remote file overwrite'
  source=Path(row['local']['path']);assert binding(source)==row['local']
  with source.open('rb') as stream:ftp.storbinary('STOR '+str(destination),stream,blocksize=65536)
  assert ftp.size(str(destination))==row['local']['bytes'];sha=hashlib.sha256();count=0
  def received(block):
   nonlocal count
   count+=len(block)
   if count>row['local']['bytes'] or time.monotonic()>deadline:raise ValueError('Readback bounds')
   sha.update(block)
  ftp.retrbinary('RETR '+str(destination),received,blocksize=65536);assert count==row['local']['bytes'] and sha.hexdigest()==row['local']['sha256'],'Remote readback mismatch'
  assert binding(source)==row['local'];result=dict(remote=str(destination),bytes=count,sha256=sha.hexdigest());records.append(result);journal.write(json.dumps(result)+'\n');journal.flush()
 return dict(remoteRoot=remote,remoteGameDir=report['remoteGameDir'],remoteConfig=report['remoteConfig'],files=records,fileCount=len(records),totalBytes=sum(r['bytes'] for r in records),allFullReadbacksVerified=True,originalWorldsTouched=False,originalConfigTouched=False,sessionLockUploaded=False)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--upload',action='store_true');ap.add_argument('--host',default='192.168.1.18');ap.add_argument('--port',type=int,default=2121);args=ap.parse_args()
 rp=ROOT/'artifacts/minecraft-pregen-world-v3.json';report=json.loads(rp.read_text(encoding='utf-8'));remote=validate(report)
 if not args.upload:print(json.dumps(dict(status='local_fixture_verified_no_connection_opened',remoteRoot=remote,files=report['fileCount'],bytes=report['totalBytes'])));return
 target=ROOT/'artifacts/minecraft-pregen-world-delivery-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-pregen-world-delivery-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 result=dict(schema=1,status='unique_pregenerated_world_upload_incomplete',sourceReport=binding(rp),sourceManifest=report['manifest'],stageScript=binding(__file__),validator=binding(Path(__file__).with_name('world_check_v2.py')),endpoint=args.host+':'+str(args.port),consoleWorldLoadVerified=False,nativeGameplayVerified=False)
 try:
  with (out/'transfer.jsonl').open('w',encoding='utf-8') as journal,FTP(timeout=45) as ftp:
   ftp.connect(args.host,args.port);ftp.login();result.update(transfer(ftp,report,journal,time.monotonic()+600))
  result['status']='pregenerated_world_copied_to_unused_profile_with_full_readbacks'
 except Exception as problem:
  result['error']=str(problem);(out/'incomplete.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');raise
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),remoteGameDir=result['remoteGameDir'],files=result['fileCount'],bytes=result['totalBytes'])),flush=True)
if __name__=='__main__':main()
