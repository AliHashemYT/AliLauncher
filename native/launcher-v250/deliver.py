"""AliLauncher by AliHashemYT: one FTP connection, no overwrite, full readback."""
from ftplib import FTP
import argparse, hashlib, json, uuid
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='192.168.1.29');parser.add_argument('--port',type=int,default=2121);args=parser.parse_args()
    receipt=ROOT/'artifacts/alilauncher-dev250-package-v1.json';r=json.loads(receipt.read_text(encoding='utf8'))
    pkg=Path(r['package']['path']);assert bind(pkg)==r['package']
    assert r['appVersion']=='2.50' and r['titleId']=='PSJV00004' and r['all15Java17PreflightMatchesExtractedPackage']
    remote='/data/pkg/AliLauncher-Mega-Dev-2.50.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
    out=output('alilauncher-dev250-delivery');result=dict(schema=1,sourceCommit=r['sourceCommit'],buildId=r['buildId'],package=r['package'],remote=remote,endpoint=args.host+':'+str(args.port),uploaded=False,completeReadbackVerified=False,privateOnly=True,
        knownLimitations=['Physical PS4 USB/UI/gameplay acceptance remains pending.','No matched Cyrene chunk-speedup measurement or runtime optimization is claimed.','Private archived-dependency build; redistribution/authentication permission gates remain separate.','USB mrpack installation is limited to the existing 1.20.1 Fabric installer and may require loader preparation.'])
    try:
        with FTP(timeout=30) as ftp:
            ftp.connect(args.host,args.port);ftp.login();ftp.cwd('/data/pkg');assert ftp.pwd()=='/data/pkg';ftp.voidcmd('TYPE I')
            assert remote.rsplit('/',1)[-1] not in {n.rsplit('/',1)[-1] for n in ftp.nlst()},'Preserve existing package'
            count=0;nextProgress=128*1024*1024
            def sent(data):
                nonlocal count,nextProgress
                count+=len(data)
                if count>=nextProgress:print('FTP upload bytes',count,flush=True);nextProgress+=128*1024*1024
            with pkg.open('rb') as stream:ftp.storbinary('STOR '+temporary,stream,1024*1024,sent)
            assert count==r['package']['bytes'];ftp.rename(temporary,remote);result['uploaded']=True
            digest=hashlib.sha256();count=0;nextProgress=128*1024*1024
            print('Upload complete; reading back complete file',flush=True)
            def receive(data):
                nonlocal count,nextProgress
                count+=len(data);digest.update(data)
                if count>=nextProgress:print('FTP readback bytes',count,flush=True);nextProgress+=128*1024*1024
            ftp.retrbinary('RETR '+remote,receive,1024*1024)
            assert count==r['package']['bytes'] and digest.hexdigest()==r['package']['sha256']
            assert ftp.size(remote)==count
            result.update(completeReadbackVerified=True,readbackBytes=count,readbackSha256=digest.hexdigest())
    except Exception as failure:
        result['error']=type(failure).__name__
        (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
        report('alilauncher-dev250-delivery-v1.json',result)
        raise
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    report('alilauncher-dev250-delivery-v1.json',result)

if __name__=='__main__':main()
