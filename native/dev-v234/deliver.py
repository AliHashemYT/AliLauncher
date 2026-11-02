#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.
One FTP session; unique upload; complete final-file readback. No console control.
"""
from pathlib import Path
from ftplib import FTP
from datetime import datetime,timezone
import argparse,hashlib,json,time,uuid
from build import bind
def main():
    p=argparse.ArgumentParser();p.add_argument('--package-receipt',type=Path,required=True);p.add_argument('--host',default='192.168.1.15');p.add_argument('--port',type=int,default=2121)
    p.add_argument('--filename',default='AliLauncher-Dev-2.34.pkg');p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
    if Path(a.filename).name!=a.filename or not a.filename.endswith('.pkg') or any(c in a.filename for c in '\\/:\r\n'):raise ValueError('Unique simple PKG filename required')
    if a.receipt.exists():raise ValueError('Delivery receipt already exists')
    report=json.loads(a.package_receipt.read_text(encoding='utf8'));package=Path(report['package']['path']);assert bind(package)==report['package']
    assert report['metadata']['prismOverridePersonalOnly'] and report['metadata']['clientScopedEncryptedStorage']
    assert not report['metadata']['distributionPermitted'] and not report['metadata']['prismPermissionVerified']
    remote='/data/pkg/'+a.filename;temp=remote+'.uploading-'+uuid.uuid4().hex
    result={'schema':1,'sourceCommit':report['sourceCommit'],'buildId':report['buildId'],'package':report['package'],'pkgFilename':a.filename,
            'remote':remote,'endpoint':a.host+':'+str(a.port),'uploadSucceeded':False,'fullReadbackVerified':False,'physicalPs4Tested':False,
            'limitations':report['knownLimitations'],'installOrLaunchPerformed':False}
    start=time.monotonic();sent=0;received=0;last=0
    def progress(kind,count):
        nonlocal last
        now=time.monotonic()
        if now-last>=10:print(kind,count,'/',report['package']['bytes'],flush=True);last=now
    try:
        with FTP(timeout=30)as ftp:
            ftp.connect(a.host,a.port);ftp.login();ftp.cwd('/data/pkg');assert ftp.pwd()=='/data/pkg';ftp.voidcmd('TYPE I')
            names={n.rsplit('/',1)[-1]for n in ftp.nlst()}
            if a.filename in names:raise FileExistsError('Refusing to overwrite existing PKG')
            if 'AliLauncher-2.31.pkg' not in names:raise FileNotFoundError('Expected remote rollback package absent; no upload attempted')
            def uploaded(data):
                nonlocal sent
                sent+=len(data);progress('Uploaded',sent)
            with package.open('rb')as f:ftp.storbinary('STOR '+temp,f,1024*1024,uploaded)
            assert sent==report['package']['bytes'];ftp.rename(temp,remote);result['uploadSucceeded']=True
            digest=hashlib.sha256()
            def readback(data):
                nonlocal received
                received+=len(data);digest.update(data);progress('Read back',received)
            ftp.retrbinary('RETR '+remote,readback,1024*1024)
            result.update(receivedBytes=received,remoteSha256=digest.hexdigest())
            assert received==report['package']['bytes'] and digest.hexdigest()==report['package']['sha256'],'Complete uploaded file differs'
            result['fullReadbackVerified']=True;result['status']='uploaded_and_complete_sha256_readback_verified'
    except Exception as error:
        result['status']='delivery_failed';result['failureType']=type(error).__name__;result['sanitizedReason']=str(error)[:240];raise
    finally:
        result['elapsedSeconds']=round(time.monotonic()-start,3);result['utc']=datetime.now(timezone.utc).isoformat()
        a.receipt.parent.mkdir(parents=True,exist_ok=True)
        with a.receipt.open('x',encoding='utf8',newline='\n')as f:f.write(json.dumps(result,indent=2)+'\n')
    print('DELIVERY_VERIFIED',remote,report['package']['sha256'],flush=True)
if __name__=='__main__':main()
