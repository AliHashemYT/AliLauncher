"""AliLauncher by AliHashemYT. Read-only recovery of SDL-referenced parent logs.

Recent numeric run IDs may wrap; recover explicitly referenced same-build
parents instead of assuming that the numerically largest eight are all runs.
Never read worlds, account storage or arbitrary remote paths.
"""
import hashlib,json,re,sys
from ftplib import FTP
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    assert len(sys.argv)==2 and re.fullmatch(r'minecraft263-game[0-9]+-console-collection-v1.json',sys.argv[1])
    source=ROOT/'artifacts'/sys.argv[1];base=json.loads(source.read_text(encoding='utf8'));expected=base['expectedGameBuildId'];parents=set()
    for row in base['files']:
        p=Path(row['file']['path']);assert bind(p)==row['file']
        if re.fullmatch(r'sdl-[0-9]+-trace.jsonl',p.name):
            head=json.loads(p.read_bytes().splitlines()[0])
            if head.get('buildId')==expected and re.fullmatch(r'[0-9]{1,20}',str(head.get('parentRunId',''))):parents.add('j25-'+str(head['parentRunId']))
    missing=parents-set(base['matchingRunPrefixes']);out=output('minecraft263-missing-parent-logs');rows=[];total=0;selected=[]
    if missing:
        with FTP(timeout=20) as f:
            f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I');root='/data/ps4java/port263';names={x.rsplit('/',1)[-1] for x in f.nlst(root)}
            def get(name):
                nonlocal total
                assert re.fullmatch(r'j25-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|timeout\.json|native-startup\.jsonl|fault\.jsonl|(?:vm|java|startup|c1|hs-error)\.log(?:\.[0-9]+)?)',name)
                remote=root+'/'+name;size=f.size(remote);assert size is not None and size<=4*1024*1024 and total+size<=64*1024*1024
                blocks=[];count=0
                def block(b):
                    nonlocal count
                    count+=len(b);assert count<=size;blocks.append(b)
                f.retrbinary('RETR '+remote,block,65536);assert count==size and f.size(remote)==size
                data=b''.join(blocks);p=out/name;p.write_bytes(data);rows.append(dict(remote=remote,file=bind(p)));total+=size;return data
            for stem in sorted(missing):
                name=stem+'-trace.jsonl'
                if name not in names:continue
                head=json.loads(get(name).splitlines()[0])
                if head.get('buildId')!=expected or str(head.get('runId'))!=stem[4:]:continue
                selected.append(stem)
                for name in sorted(names):
                    if name.startswith(stem+'-') and name!=stem+'-trace.jsonl' and re.fullmatch(re.escape(stem)+r'-(?:summary\.json|timeout\.json|native-startup\.jsonl|fault\.jsonl|(?:vm|java|startup|c1|hs-error)\.log(?:\.[0-9]+)?)',name):get(name)
    result=dict(schema=1,status='referenced_parent_collection_completed',source=bind(source),expectedGameBuildId=expected,outputDirectory=str(out),requestedParents=sorted(missing),matchingParents=selected,files=rows,bytes=total,readOnly=True,worldsRead=False,accountsRead=False)
    report(sys.argv[1].replace('-console-collection-','-parent-collection-'),result)
if __name__=='__main__':main()
