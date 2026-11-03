"""AliLauncher by AliHashemYT. Read-only bounded named native diagnostic logs.

These logs can contain earlier titles' records. Preserve them unchanged and
correlate ELF anchors/callers before assigning a message to a particular run.
"""
import json,re,sys
from ftplib import FTP,error_perm
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
def main():
    assert len(sys.argv)==2 and re.fullmatch(r'[0-9]{3}',sys.argv[1]);version=sys.argv[1];source=ROOT/('artifacts/minecraft263-game'+version+'-console-collection-v1.json');base=json.loads(source.read_text(encoding='utf8'));out=output('minecraft263-game'+version+'-native-abort');rows=[];missing=[]
    with FTP(timeout=20) as f:
        f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
        for remote in ['/data/orbis-abort.log','/data/tempest-vkloader.log']:
            try:size=f.size(remote)
            except error_perm:missing.append(remote);continue
            assert size is not None and size<=4*1024*1024;chunks=[];count=0
            def block(b):
                nonlocal count
                count+=len(b);assert count<=size;chunks.append(b)
            f.retrbinary('RETR '+remote,block,65536);assert count==size and f.size(remote)==size;p=out/remote.rsplit('/',1)[-1];p.write_bytes(b''.join(chunks));rows.append(dict(remote=remote,file=bind(p)))
    report('minecraft263-game'+version+'-native-abort-collection-v1.json',dict(schema=1,status='read_only_named_native_abort_logs_collected',expectedGameBuildId=base['expectedGameBuildId'],sourceCollection=bind(source),outputDirectory=str(out),files=rows,missing=missing,readOnly=True,accountsRead=False,worldsRead=False,nativeAbortLogsRequireExplicitRunCorrelation=True))
if __name__=='__main__':main()
