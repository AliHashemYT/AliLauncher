"""Private entitled-console preparation; proprietary content never enters PKG/Git.

AliLauncher — created and maintained by AliHashemYT. One FTP connection. No
world/account directories are read; each public content file is fully read back.
The game still requires its separately authenticated short-lived launch token.
"""
import hashlib,json,sys,uuid
from ftplib import FTP,error_perm
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-private-content-delivery');p=ROOT/'artifacts/minecraft263-content-v1.json';r=json.loads(p.read_text(encoding='utf8'))
    evidence=json.loads(Path(r['ownershipEvidence']['path']).read_text(encoding='utf8'))
    assert evidence['readOnly'] and any(s['stage']=='java_ownership_and_profile_verified' for s in evidence['timeCorrelatedAuthStages'])
    assert r['assetsFetched'] and r['launchAuthenticationStillRequired']
    folder=Path(r['directory']);base='/data/ps4java/port263/content';verified=[];directories=set()
    receipt=dict(schema=1,status='preparing',outputDirectory=str(out),contentReceipt=bind(p),remoteRoot=base,files=verified,worldsReadOrModified=False,accountsRead=False,gameLaunchAuthenticationStillRequired=True,consoleExecuted=False)
    def save():
        data=json.dumps(receipt,indent=2)+'\n';(out/'delivery.json').write_text(data,encoding='utf8');(ROOT/'artifacts/minecraft263-content-delivery-v1.json').write_text(data,encoding='utf8')
    def readback(f,target,expected):
        h=hashlib.sha256();total=0
        def block(data):
            nonlocal total
            h.update(data);total+=len(data)
            if total>expected['bytes']:raise ValueError('Oversized remote experimental content')
        f.retrbinary('RETR '+target,block,256*1024)
        assert total==expected['bytes'] and h.hexdigest()==expected['sha256'],'Experimental content readback mismatch'
        return total
    try:
        with FTP(timeout=30) as f:
            f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
            for index,row in enumerate(r['files'],1):
                file=row['file'];local=Path(file['path']);assert bind(local)==file
                relative=local.relative_to(folder).as_posix();assert relative and '..' not in relative.split('/') and not any(c in relative for c in '\\:\r\n')
                remote=base+'/'+relative;parent=remote.rsplit('/',1)[0];current=''
                for part in parent.split('/'):
                    if not part:continue
                    current+='/'+part
                    if current in directories:continue
                    try:f.cwd(current)
                    except error_perm:
                        assert current.startswith('/data/ps4java/port263'),'Never create unrelated directories'
                        f.mkd(current);f.cwd(current)
                    assert f.pwd().rstrip('/')==current;directories.add(current)
                try:size=f.size(remote)
                except error_perm as e:
                    if not str(e).startswith('550'):raise
                    size=None
                if size is not None:
                    assert size==file['bytes'],'Preserve existing mismatched file; explicit repair required'
                    readback(f,remote,file);reused=True
                else:
                    temporary=remote+'.uploading-'+uuid.uuid4().hex
                    with local.open('rb') as stream:f.storbinary('STOR '+temporary,stream,256*1024)
                    readback(f,temporary,file);f.rename(temporary,remote);reused=False
                verified.append(dict(path=relative,bytes=file['bytes'],sha256=file['sha256'],completeReadback=True,reused=reused))
                if index%250==0:receipt['status']='uploading';save();print('VERIFIED_PRIVATE_CONTENT',index,'/',len(r['files']),flush=True)
        receipt['status']='all_private_content_full_SHA256_readback_verified';save();print('CONTENT_DELIVERY_RECEIPT',out/'delivery.json',flush=True)
    except Exception as failure:
        receipt['status']='incomplete';receipt['failureType']=type(failure).__name__;save();raise
if __name__=='__main__':main()
