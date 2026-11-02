"""Read-only, bounded FTP archive. Never changes live instances or follows links."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
from ftplib import FTP
import hashlib, json, re

BASE='/data/ps4java/launcher/v1'
OUT=Path('H:/PS4-Java-Builds/launcher-preserved-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
OUT.mkdir(parents=True)
files=[]; errors=[]; total=0
with FTP(timeout=30) as ftp:
 ftp.connect('192.168.1.18',2121); ftp.login(); ftp.voidcmd('TYPE I')
 def walk(remote, relative, depth=0):
  global total
  if depth>32: raise ValueError('directory depth bound')
  lines=[]; ftp.retrlines('LIST '+remote,lines.append)
  for line in lines:
   parts=line.split(None,8)
   if len(parts)!=9: raise ValueError('unrecognized FTP LIST')
   kind=parts[0][0]; name=parts[8]
   if name in ('.','..'): continue
   if name.startswith('account.vault') or name.startswith('.account-vault-'): continue # Account storage is never part of diagnostic/world archives.
   if any(c in name for c in '\\/:\r\n\x00') or PurePosixPath(name).name!=name: raise ValueError('unsafe FTP name')
   dest=OUT/relative/name; path=remote+'/'+name
   if kind=='l': errors.append({'remote':path,'reason':'symbolic link not followed'}); continue
   if kind=='d':
    dest.mkdir(parents=True,exist_ok=True); walk(path,relative/name,depth+1); continue
   if kind!='-': errors.append({'remote':path,'reason':'unsupported entry'}); continue
   expected=int(parts[4]); total+=expected
   if total>16*1024**3 or len(files)>=60000: raise ValueError('archive bound')
   before=ftp.size(path)
   dest.parent.mkdir(parents=True,exist_ok=True)
   digest=hashlib.sha256(); received=0
   with dest.open('xb') as f:
    def receive(data):
     nonlocal received
     received+=len(data)
     if received>expected: raise ValueError('source grew while reading')
     digest.update(data); f.write(data)
    ftp.retrbinary('RETR '+path,receive,65536)
   after=ftp.size(path)
   stable=received==expected==before==after
   files.append(dict(remote=path,path=str(dest),bytes=received,sha256=digest.hexdigest(),sizeStable=stable))
   if not stable: errors.append({'remote':path,'reason':'live file changed; snapshot not certified'})
 walk(BASE,PurePosixPath('.'))
receipt=dict(schema=1,readOnly=True,root=BASE,files=files,errors=errors,bytes=total,worldConsistency='No console writes or application closure requested. A changing live world is not a crash-consistent backup.')
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'receipt':str(OUT/'receipt.json'),'files':len(files),'bytes':total,'errors':len(errors)}),flush=True)
