"""Collect one real C2 game trace with a distinct 2.56 marker, omitting account and world data."""
import argparse
import json
import re
import sys
from ftplib import FTP
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import bind, output


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--host',required=True)
    parser.add_argument('--port',type=int,default=2121)
    args=parser.parse_args()
    out=output('alilauncher-c2-game261-evidence')
    records=[]
    with FTP(timeout=15) as ftp:
        ftp.connect(args.host,args.port)
        ftp.login()
        ftp.cwd('/data/ps4java/gpu-probe')
        ftp.voidcmd('TYPE I')
        names={name.rsplit('/',1)[-1] for name in ftp.nlst()}
        ids=sorted((int(match[1]) for name in names if (match:=re.fullmatch(r'v227-(\d{10,20})-trace\.jsonl',name))),reverse=True)
        for run in ids[:32]:
            prefix=f'v227-{run}-'
            name=prefix+'trace.jsonl'
            size=ftp.size(name)
            if size is None or size>256*1024:continue
            sample=bytearray()
            def receive(block):
                if len(sample)+len(block)>256*1024:raise OSError('Trace grew beyond sample limit')
                sample.extend(block)
            ftp.retrbinary('RETR '+name,receive)
            if b'"javaStage":"C2 256 options entered"' not in sample:continue
            directory=out/str(run);directory.mkdir()
            (directory/name).write_bytes(sample)
            files=[bind(directory/name)]
            for suffix in ['fault.json','hs_err.log','vm-output.log','gc.log','minecraft-exit.json']:
                leaf=prefix+suffix
                if leaf not in names:continue
                before=ftp.size(leaf)
                if before is None or before>8*1024*1024:continue
                with (directory/leaf).open('xb') as stream:
                    def write(block):
                        if stream.tell()+len(block)>8*1024*1024:raise OSError('Run log exceeded size limit')
                        stream.write(block)
                    ftp.retrbinary('RETR '+leaf,write)
                files.append(bind(directory/leaf))
            records.append(dict(run=run,files=files))
            break
    (out/'receipt.json').write_text(json.dumps(dict(build='2.59',runs=records,readOnly=True),indent=2))
    print(out,'matching runs',len(records))


if __name__=='__main__':main()
