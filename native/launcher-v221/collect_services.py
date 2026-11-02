"""Read-only bounded service receipts; deliberately excludes account storage and credentials."""
from pathlib import Path
from ftplib import FTP
from datetime import datetime,timezone
import json,re,hashlib
out=Path('G:/OrbisCraft-Builds/native-launcher-console-2.21')/datetime.now(timezone.utc).strftime('services-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
base='/data/ps4java/launcher/v1';rows=[];errors=[]
def safe(o):
 if isinstance(o,dict):return {k:('[redacted]' if re.search(r'token|password|secret|device.code|user.code|authorization|uuid|username',k,re.I) else safe(v)) for k,v in o.items()}
 if isinstance(o,list):return [safe(v) for v in o]
 if isinstance(o,str):return re.sub(r'(?i)(Bearer|XBL3[.]0) +[^ \r\n]+',r'\1 [redacted]',o)
 return o
with FTP(timeout=25) as f:
 f.connect('192.168.1.18',2121);f.login();f.voidcmd('TYPE I')
 def grab(remote,kind):
  try:
   size=f.size(remote)
   if size is None or size>2*1024*1024:raise ValueError('bound')
   blocks=[];f.retrbinary('RETR '+remote,blocks.append);raw=b''.join(blocks)
   if len(raw)!=size:raise ValueError('changed')
   data=raw.decode('utf-8')
   if remote.endswith('.json'):data=json.dumps(safe(json.loads(data)),indent=2)+'\n'
   else:data=re.sub(r'(?im)^(.*(?:token|secret|password|deviceCode|userCode).*?)=.*$',r'\1=[redacted]',data)
   dest=out/remote.removeprefix(base+'/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(data,encoding='utf-8')
   rows.append(dict(remote=remote,kind=kind,sourceBytes=size,sourceSha256=hashlib.sha256(raw).hexdigest(),sanitizedPath=str(dest),stable=f.size(remote)==size))
  except Exception as e:errors.append(dict(remote=remote,error=type(e).__name__))
 f.cwd(base+'/jobs')
 for name in f.nlst():
  name=name.rsplit('/',1)[-1]
  if not re.fullmatch(r'(j-[a-f0-9]+-[0-9]+|install-[a-f0-9]+)',name):continue
  for leaf in ['request.json','result.json','display.ini','progress.json']:
   grab(base+'/jobs/'+name+'/'+leaf,'service')
 grab(base+'/shared/1.20.1/installed.json','official_installation')
 grab(base+'/shared/1.20.1/launch.properties','official_configuration')
 f.cwd(base+'/instances')
 for name in f.nlst():
  name=name.rsplit('/',1)[-1]
  if re.fullmatch(r'i-[A-Za-z0-9_-]+',name):grab(base+'/instances/'+name+'/instance.ini','instance')
(out/'receipt.json').write_text(json.dumps(dict(readOnly=True,accountFilesExcluded=True,files=rows,errors=errors),indent=2)+'\n');print(out/'receipt.json')
