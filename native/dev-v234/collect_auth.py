#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.
Read-only, bounded project auth-stage collection. No accounts/vaults/SaveData.
"""
from pathlib import Path
from ftplib import FTP
from datetime import datetime,timezone
import argparse,hashlib,json,re
STAGES={'microsoft_authenticated','xbox_authenticated','xsts_authenticated','minecraft_authenticated','java_ownership_and_profile_verified'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--delivery',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--host',default='192.168.1.15');p.add_argument('--port',type=int,default=2121);a=p.parse_args()
    delivery=json.loads(a.delivery.read_text(encoding='utf8'));assert delivery['fullReadbackVerified']
    start=int(datetime.fromisoformat(delivery['utc']).timestamp());build=delivery['buildId'];out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    files=[];lifecycle=[];auth=[];storage=[];errors=[];total=0;root='/data/ps4java/launcher/v1'
    with FTP(timeout=25)as ftp:
        ftp.connect(a.host,a.port);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd(root)
        names={n.rsplit('/',1)[-1]for n in ftp.nlst()}
        stages=sorted(n for n in names if re.fullmatch(r'auth-stages-2\.27-[0-9]{1,10}\.jsonl',n))
        if len(stages)>64:raise ValueError('Too many historical stage logs; select a narrower collection before continuing')
        selected=[n for n in ['lifecycle.jsonl','service-bootstrap-2.27.log','account-storage-2.27.jsonl',*stages]if n in names]
        for name in selected:
            size=ftp.size(name)
            if size is None or size<0 or size>4*1024*1024 or total+size>16*1024*1024:
                errors.append({'name':name,'reason':'log_size_bound'});continue
            digest=hashlib.sha256();count=0;path=out/name
            with path.open('xb')as file:
                def receive(block):
                    nonlocal count
                    count+=len(block)
                    if count>4*1024*1024:raise ValueError('Live project log exceeded collection bound')
                    digest.update(block);file.write(block)
                ftp.retrbinary('RETR '+name,receive,65536)
            total+=count;files.append({'name':name,'sourceBytes':count,'sha256':digest.hexdigest(),'stable':size==count==ftp.size(name)})
            if name.endswith('.jsonl'):
                for line in path.read_text(encoding='utf8',errors='replace').splitlines():
                    try:row=json.loads(line)
                    except ValueError:continue
                    if name=='lifecycle.jsonl' and row.get('buildId')==build:lifecycle.append(row)
                    if name=='account-storage-2.27.jsonl' and row.get('utcSeconds',0)>=start and row.get('stage') in {'client_probe','client_read','client_write','client_forget','mount_failed','unmount_failed'}:
                        storage.append({'stage':row['stage'],'code':row.get('code'),'utcSeconds':row['utcSeconds']})
                    if name.startswith('auth-stages-') and row.get('unixTime',0)>=start and row.get('stage')in STAGES:
                        auth.append({'log':name,'stage':row['stage'],'unixTime':row['unixTime']})
    report={'schema':1,'buildId':build,'deliveryPackageSha256':delivery['package']['sha256'],'readOnly':True,'accountStoresRead':False,'userWorldsRead':False,
            'files':files,'errors':errors,'lifecycle':lifecycle,'timeCorrelatedAuthStages':auth,'timeCorrelatedStorageStages':storage,'gameplayPassInferred':False,
            'scope':'Frontend build ID plus timestamp-correlated historical engine stage labels; no account data or HTTP response bodies.'}
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps({'files':len(files),'buildId':build,'stages':[r['stage']for r in auth],'receipt':str(out/'receipt.json')}))
if __name__=='__main__':main()
