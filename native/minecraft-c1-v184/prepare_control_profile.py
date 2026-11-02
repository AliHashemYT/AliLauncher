from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json,hashlib
from common import ROOT,bind
target=ROOT/'artifacts/chunk-stream-control-profile-1.84-v1.json';assert not target.exists();base=ROOT/'artifacts/chunk-stream-profile-1.84-v1.json';b=json.loads(base.read_text());remote=b['remoteProfile']+'/vanilla-game';rows=[]
with FTP(timeout=30)as f:
 f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');f.cwd(b['remoteProfile']);assert 'vanilla-game'not in {Path(n).name for n in f.nlst()};f.mkd(remote);created={remote}
 for entry in b['files']:
  if '/game/'not in entry['remote']:continue
  suffix=entry['remote'].split('/game/',1)[1];destination=remote+'/'+suffix;parts=suffix.split('/')[:-1];parent=remote
  for part in parts:
   parent+='/'+part
   if parent not in created:f.mkd(parent);created.add(parent)
  local=Path(entry['local']['path']);assert bind(local)==entry['local']
  with local.open('rb')as stream:f.storbinary('STOR '+destination,stream,65536)
  h=hashlib.sha256();n=[0]
  def block(data):h.update(data);n[0]+=len(data)
  f.retrbinary('RETR '+destination,block,65536);assert h.hexdigest()==entry['local']['sha256']and n[0]==entry['local']['bytes'];rows.append(dict(remote=destination,source=entry['local'],fullReadbackVerified=True))
result=dict(schema=1,status='separate_vanilla_control_copy_matches_optimized_initial_save_and_options',optimizedProfile=bind(base),remoteControlGameDirectory=remote,files=rows,existingSavesOverwritten=False,configurationFileChanged=False,scope='Same initial world/options as optimized184. mode=vanilla selects this separate sibling at startup; mode=tile selects game. Changing mode never overwrites a save. Route, OS disk caches and shader-cache warmth still require controlled testing.')
target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),files=len(rows),remote=remote)))
