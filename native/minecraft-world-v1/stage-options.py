"""Apply a reversible low-load test preset to this project's stopped game only."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP,error_perm
from io import BytesIO
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];DIRECTORY='/data/ps4java/minecraft-1.20.1/game'
PRESET={'renderDistance':'2','simulationDistance':'5','graphicsMode':'0','mipmapLevels':'0','maxFps':'30','enableVsync':'false','renderClouds':'false','particles':'2','entityShadows':'false','biomeBlendRadius':'0'}
def bound(p):p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 target=ROOT/'artifacts/minecraft-performance-options-1.63.json';assert not target.exists()
 delivery=json.loads((ROOT/'artifacts/gpu-window-delivery-1.63.json').read_text());assert delivery['transferVerified'] and delivery['endpoint']=='192.168.1.18:2121'
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out=Path('D:/PS4-Java-Builds/minecraft-performance-options-1.63')/('run-'+stamp);out.mkdir(parents=True)
 backup='options-before-163-'+stamp+'.txt';temporary='options-preset-163-'+stamp+'.tmp'
 with FTP(timeout=30) as ftp:
  ftp.connect('192.168.1.18',2121);ftp.login();ftp.cwd(DIRECTORY);ftp.voidcmd('TYPE I');names={Path(n).name for n in ftp.nlst()};assert 'options.txt' in names and backup not in names and temporary not in names
  def read(name):
   size=ftp.size(name);assert type(size) is int and 0<=size<=131072;data=bytearray()
   def append(b):
    assert len(data)+len(b)<=size;data.extend(b)
   ftp.retrbinary('RETR '+DIRECTORY+'/'+name,append);assert len(data)==size;return bytes(data)
  before=read('options.txt');assert read('options.txt')==before,'Options changing; game may be running'
  original=out/'options-before.txt';original.write_bytes(before);text=before.decode('utf-8');lines=text.splitlines();seen=set();updated=[]
  for line in lines:
   key=line.split(':',1)[0]
   if key in PRESET:
    assert key not in seen;updated.append(key+':'+PRESET[key]);seen.add(key)
   else:updated.append(line)
  updated.extend(k+':'+v for k,v in PRESET.items() if k not in seen);after=('\n'.join(updated)+'\n').encode();assert len(after)<=131072
  candidate=out/'options-preset.txt';candidate.write_bytes(after);ftp.storbinary('STOR '+DIRECTORY+'/'+temporary,BytesIO(after));assert read(temporary)==after and read('options.txt')==before
  ftp.rename(DIRECTORY+'/options.txt',DIRECTORY+'/'+backup)
  try:ftp.rename(DIRECTORY+'/'+temporary,DIRECTORY+'/options.txt')
  except Exception:ftp.rename(DIRECTORY+'/'+backup,DIRECTORY+'/options.txt');raise
  assert read('options.txt')==after and read(backup)==before
 report=dict(schema=1,status='temporary_performance_preset_applied_with_original_options_preserved',delivery=bound(ROOT/'artifacts/gpu-window-delivery-1.63.json'),source=bound(__file__),endpoint='192.168.1.18:2121',remoteOptions=DIRECTORY+'/options.txt',remoteBackup=DIRECTORY+'/'+backup,original=bound(original),preset=bound(candidate),changedSettings=PRESET,windowResolutionChanged=False,physicalFramebuffer=[1280,720],worldFilesModified=False,otherSettingsPreserved=True,performanceImprovementMeasured=False)
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),remoteBackup=report['remoteBackup'])),flush=True)
if __name__=='__main__':main()
