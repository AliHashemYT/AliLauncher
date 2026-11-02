"""AliLauncher by AliHashemYT. Read-only, build-correlated console evidence."""
import hashlib,json,re,sys
from pathlib import Path
from ftplib import FTP,error_perm
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    deliveryPath=ROOT/'artifacts/alilauncher-dev235-delivery-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf8'));expected=delivery['gameBuildId'];out=output('minecraft263-game-console');rows=[];skipped=[];total=0
    result=dict(schema=1,status='collecting',readOnly=True,expectedGameBuildId=expected,delivery=bind(deliveryPath),outputDirectory=str(out),files=rows,skipped=skipped,accountsRead=False,worldsRead=False,titleScreenNotInferredFromPresentation=True)
    def get(f,remote,folder):
        nonlocal total
        size=f.size(remote)
        if size is None or size>4*1024*1024 or total+size>64*1024*1024:skipped.append(dict(path=remote,reason='bounded_size_limit'));return None
        chunks=[];count=0
        def block(b):
            nonlocal count
            count+=len(b)
            if count>size:raise ValueError('Remote log changed beyond announced size')
            chunks.append(b)
        f.retrbinary('RETR '+remote,block,65536)
        data=b''.join(chunks);folder.mkdir(exist_ok=True);p=folder/remote.rsplit('/',1)[-1]
        # Mutable live logs may grow: retry later rather than fabricate stability.
        after=f.size(remote)
        if size!=count or after!=size:skipped.append(dict(path=remote,reason='live_log_changed_during_read'));return None
        p.write_bytes(data);total+=len(data);rows.append(dict(remote=remote,file=bind(p)));return data
    try:
        with FTP(timeout=20) as f:
            f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I');root='/data/ps4java/port263';names={s.rsplit('/',1)[-1] for s in f.nlst(root)}
            selected=[]
            for prefix in ['j25','sdl']:
                candidates=sorted([n for n in names if re.fullmatch(prefix+r'-[0-9]+-trace\.jsonl',n)],key=lambda n:int(n.split('-')[1]),reverse=True)[:8]
                for name in candidates:
                    data=get(f,root+'/'+name,out/'port263')
                    if data is None:continue
                    first=data.splitlines()[0] if data else b'{}'
                    try:header=json.loads(first)
                    except (ValueError,UnicodeError):continue
                    if header.get('buildId')!=expected:continue
                    stem=name.removesuffix('-trace.jsonl');selected.append(stem)
                    for candidate in sorted(names):
                        if candidate==name or not candidate.startswith(stem+'-'):continue
                        if re.fullmatch(re.escape(stem)+r'-(?:summary|timeout)\.json|'+re.escape(stem)+r'-(?:native-startup|fault)\.jsonl|'+re.escape(stem)+r'-(?:vm|java|startup|c1|hs-error|driver)\.log(?:\.[0-9]+)?',candidate):get(f,root+'/'+candidate,out/'port263')
            get(f,'/data/ps4java/launcher/v1/lifecycle.jsonl',out/'launcher')
        result.update(status='bounded_console_logs_collected',matchingRunPrefixes=selected,bytes=total)
    finally:
        (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');report('minecraft263-game-console-collection-v1.json',result)
if __name__=='__main__':main()
