"""Install only the exact private official-client test input, with full FTP readback."""
from datetime import datetime,timezone
from pathlib import Path
from ftplib import FTP,error_perm
import argparse,hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
REMOTE='/data/ps4java/runtime-validation/minecraft-1.20.1-client.jar'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--host',required=True);parser.add_argument('--port',type=int,default=2121);a=parser.parse_args()
    target=ROOT/'artifacts/minecraft-entry-client-delivery-v1.json';assert not target.exists()
    source=ROOT/'artifacts/minecraft-entry-probe-reference-v1.json';ref=json.loads(source.read_text());row=ref['officialClient'];assert binding(row['path'])==row and row['bytes']==23028853
    client=Path(row['path']);assert hashlib.sha1(client.read_bytes()).hexdigest()==ref['officialClientSha1']=='0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838'
    out=Path('D:/PS4-Java-Builds/minecraft-entry-client-delivery-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    ftp=FTP();ftp.connect(a.host,a.port,timeout=15);ftp.login();ftp.set_pasv(True);ftp.voidcmd('TYPE I')
    def size(name):
        try:return ftp.size(name)
        except error_perm as e:
            assert str(e).startswith('550'),str(e)
            return None
    def retrieve(name,destination):
        count=0
        with destination.open('xb') as file:
            def chunk(data):
                nonlocal count
                count+=len(data);assert count<=row['bytes'];file.write(data)
            ftp.retrbinary('RETR '+name,chunk,blocksize=131072)
        actual=binding(destination);assert count==row['bytes'] and actual['sha256']==row['sha256'];return actual
    reused=False;temporary=None
    try:
        try:ftp.mkd('/data/ps4java/runtime-validation')
        except error_perm as e:assert str(e).startswith('550'),str(e)
        existing=size(REMOTE)
        if existing is not None:
            assert existing==row['bytes'],'Existing private client differs; no overwrite performed'
            readback=retrieve(REMOTE,out/'existing-client-readback.jar');reused=True
        else:
            temporary='/data/ps4java/runtime-validation/.client-'+uuid.uuid4().hex+'.part'
            assert size(temporary) is None
            with client.open('rb') as file:ftp.storbinary('STOR '+temporary,file,blocksize=131072)
            assert size(temporary)==row['bytes']
            uploaded=retrieve(temporary,out/'temporary-client-readback.jar')
            assert size(REMOTE) is None,'Client appeared during staging; no overwrite performed'
            ftp.rename(temporary,REMOTE)
            readback=retrieve(REMOTE,out/'final-client-readback.jar')
    finally:
        try:ftp.quit()
        except Exception:ftp.close()
    result=dict(schema=1,status='private_official_client_staged_and_full_readback_verified',host=a.host,port=a.port,remote=REMOTE,sourceClient=row,officialSha1=ref['officialClientSha1'],readback=readback,reusedVerifiedExisting=reused,temporaryRemote=temporary,transferVerified=True,clientInsideDiagnosticPackage=False,publicRedistributionAuthorized=False,consoleExecuted=False,nativePlay=False,inputs=[binding(__file__),binding(source),row],scope='Exact private file transfer for a bounded argument-validation experiment; no credentials, game execution, remote control, account or firmware changes.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),remote=REMOTE)))
if __name__=='__main__':main()
