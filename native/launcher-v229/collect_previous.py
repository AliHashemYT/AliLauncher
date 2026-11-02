"""Read-only per-run native logs. Never retrieves account/vault files or operates the PS4 UI."""
from common import ROOT,bind
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import re,json,hashlib,argparse
parser=argparse.ArgumentParser();parser.add_argument('--host',default='192.168.1.15');parser.add_argument('--port',type=int,default=2121);parser.add_argument('--history',action='store_true',help='Include archived earlier native producers explicitly');args=parser.parse_args()
out=Path('G:/OrbisCraft-Builds/native-launcher-console-2.23')/datetime.now(timezone.utc).strftime('all-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
rows=[];errors=[];total=0
with FTP(timeout=30)as ftp:
 ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I');base='/data/ps4java/gpu-probe';ftp.cwd(base)
 names=[n.rsplit('/',1)[-1]for n in ftp.nlst()]
 selected=[]
 for name in names:
  m=re.fullmatch(r'(?:v200|v201|v202|v203|v204|v205|v206|v207|v208|v209|v210|v211|v212|v213|v214|v215|v216|v217|v218|v219|v220|v221|v222|v223)-(?:[0-9a-f-]{36}-)?([0-9]{1,20})-([A-Za-z0-9_.-]{1,96})',name)
  if m and (args.history or name.startswith('v223-')):selected.append((m[1],name))
 frontend=[('frontend','service-bootstrap-2.09.log'),('frontend','account-storage-2.09.jsonl'),('frontend','lifecycle.jsonl'),('frontend','service-bootstrap-2.00.log'),('frontend','service-bootstrap-2.12.log'),('frontend','service-bootstrap-2.13.log'),('frontend','service-bootstrap-2.14.log'),('frontend','service-bootstrap-2.23.log'),('frontend','account-storage-2.00.jsonl'),('frontend','account-storage-2.12.jsonl'),('frontend','account-storage-2.13.jsonl'),('frontend','account-storage-2.14.jsonl'),('frontend','account-storage-2.23.jsonl')]
 ftp.cwd('/data/ps4java/launcher/v1')
 available={n.rsplit('/',1)[-1]for n in ftp.nlst()}
 frontend=[row for row in frontend if row[1]in available and (args.history or '2.23' in row[1])]
 for name in available:
  name=name.rsplit('/',1)[-1]
  if re.fullmatch(r'(handoff-2\.(?:0[0-9]|1[0-9]|2[0123])-[0-9]+-[0-9]+|auth-stages-2\.(?:0[0-9]|1[0-9]|2[0123])-[0-9]+)\.jsonl',name) and (args.history or name.startswith(('handoff-2.23-','auth-stages-2.23-'))):frontend.append(('frontend',name))
 for run,name in selected+frontend:
  remote=('/data/ps4java/launcher/v1/'if run=='frontend'else base+'/')+name
  try:
   before=ftp.size(remote)
   if before is None or before<0 or before>64*1024*1024 or total+before>1024*1024*1024:raise ValueError('Bounded log collection exceeded')
   destination=out/run/name;destination.parent.mkdir(parents=True,exist_ok=True);digest=hashlib.sha256();count=0
   with destination.open('xb')as file:
    def receive(block):
     global count
     count+=len(block)
     if count>64*1024*1024:raise ValueError('Live log exceeded bound')
     digest.update(block);file.write(block)
    ftp.retrbinary('RETR '+remote,receive,65536)
   after=ftp.size(remote);total+=count;rows.append(dict(runId=run,remote=remote,local=bind(destination),sizeBefore=before,sizeAfter=after,stable=before==after==count))
  except Exception as error:errors.append(dict(runId=run,remote=remote,error=type(error).__name__))
report=dict(schema=1,readOnly=True,files=rows,errors=errors,accountFilesExcluded=True,physicalFeatureClaimsInferred=False,notes='Each game run has a separate directory. Live growing logs are explicitly marked unstable. Legacy shared hs_err_gpu1.82.log is not attributable to a particular new run without separate evidence.')
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(out/'receipt.json')
