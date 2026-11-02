"""AliLauncher by AliHashemYT: unique private PKG and complete FTP readback."""
import hashlib,json,sys,uuid
from pathlib import Path
from ftplib import FTP
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    path=ROOT/'artifacts/alilauncher-dev235-package-v1.json';r=json.loads(path.read_text(encoding='utf8'));pkg=Path(r['package']['path']);assert bind(pkg)==r['package']
    assert r['titleId']=='PSJV00004' and r['appVersion']=='2.35' and r['all15Java17PreflightMatchesExtractedPackage']
    # Never overlap this FTP session with the private content preparation.
    content=json.loads((ROOT/'artifacts/minecraft263-content-delivery-v1.json').read_text(encoding='utf8'))
    assert content['status']=='all_private_content_full_SHA256_readback_verified'
    remote='/data/pkg/AliLauncher-Dev-2.35.pkg';temporary=remote+'.uploading-'+uuid.uuid4().hex
    out=output('alilauncher-dev235-delivery')
    with FTP(timeout=30) as f:
        f.connect('192.168.1.15',2121);f.login();f.cwd('/data/pkg');assert f.pwd()=='/data/pkg';f.voidcmd('TYPE I')
        assert remote.rsplit('/',1)[-1] not in {s.rsplit('/',1)[-1] for s in f.nlst()},'Existing packages are preserved'
        with pkg.open('rb') as stream:f.storbinary('STOR '+temporary,stream,1024*1024)
        f.rename(temporary,remote);h=hashlib.sha256();total=0
        def block(b):
            nonlocal total
            total+=len(b);h.update(b)
            if total>r['package']['bytes']:raise ValueError('Oversized PKG readback')
        f.retrbinary('RETR '+remote,block,1024*1024)
    assert total==r['package']['bytes'] and h.hexdigest()==r['package']['sha256']
    result=dict(schema=1,status='uploaded_complete_SHA256_readback_verified_not_installed',sourceCommit=r['sourceCommit'],buildId=r['buildId'],gameBuildId=r['gameBuildId'],package=r['package'],packageReceipt=bind(path),contentPreparationReceipt=bind(ROOT/'artifacts/minecraft263-content-delivery-v1.json'),remote=remote,bytes=total,sha256=h.hexdigest(),fullFileReadback=True,titleId='PSJV00004',upgrade=True,consoleLaunched=False,worldsTouched=False,physicalResultsPending=True,distributionPermitted=False)
    data=json.dumps(result,indent=2)+'\n';(out/'delivery.json').write_text(data,encoding='utf8');report('alilauncher-dev235-delivery-v1.json',result)
if __name__=='__main__':main()
