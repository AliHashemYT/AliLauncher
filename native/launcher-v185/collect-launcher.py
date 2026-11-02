"""Read-only frontend lifecycle/data inventory, separate from strict game-run evidence."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import json
from common import ROOT,bind
out=Path('H:/PS4-Java-Builds/native-launcher-console-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
delivery=ROOT/'artifacts/native-launcher-delivery-1.85-v2.json';d=json.loads(delivery.read_text());assert d['transferVerified'];rows=[];errors=[]
with FTP(timeout=20)as f:
 f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I');root='/data/ps4java/launcher/v1';f.cwd(root);names={Path(n).name for n in f.nlst()}
 for name in ['lifecycle.jsonl','selected.ini','active.lock','launch.ticket','launch.ticket.previous']:
  if name not in names:continue
  data=bytearray()
  def recv(block):
   if len(data)+len(block)>1024*1024:raise ValueError('Bounded lifecycle log exceeded')
   data.extend(block)
  f.retrbinary('RETR '+root+'/'+name,recv);p=out/name;p.write_bytes(data);rows.append(dict(remote=root+'/'+name,local=bind(p)))
 f.cwd(root+'/instances');instances=[]
 for name in f.nlst():
  n=Path(name).name
  if n.startswith('i-')and all(c.isalnum()or c=='-'for c in n):instances.append(n)
report=dict(schema=1,status='frontend_lifecycle_snapshot_for_diagnosis_not_gameplay_certification',delivery=bind(delivery),files=rows,listedInstanceDirectories=instances,readOnly=True,frontendProducerCryptographicBuildIdentityPresent=False,gameReturnLifecycleCertified=False,scope='Correlate stage timestamps/reset processTime with strict v185 game traces and user observations. Aggregate frontend file alone cannot certify a fresh process.')
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(str(out/'receipt.json'))
