"""AliLauncher by AliHashemYT. Read-only bounded milestone log collection.

Raw logs remain outside Git. Account stores, job request bodies, game files and
worlds are never retrieved. No log contents are printed by this collector.
"""
import argparse, json, re
from ftplib import FTP
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='192.168.1.29');parser.add_argument('--port',type=int,default=2121);args=parser.parse_args()
    out=output('alilauncher-dev251-console');rows=[];errors=[];total=0
    with FTP(timeout=30) as ftp:
        ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I')
        def receive(remote,relative):
            nonlocal total
            try:
                size=ftp.size(remote)
                if size is None or size<0 or size>16*1024*1024 or total+size>96*1024*1024:
                    raise ValueError('Bounded log size')
                path=out/relative;path.parent.mkdir(parents=True,exist_ok=True);count=0
                with path.open('xb') as stream:
                    def block(data):
                        nonlocal count
                        count+=len(data)
                        if count>16*1024*1024:raise ValueError('Live log exceeded bound')
                        stream.write(data)
                    ftp.retrbinary('RETR '+remote,block,65536)
                total+=count;after=ftp.size(remote)
                rows.append(dict(remote=remote,local=bind(path),sizeBefore=size,sizeAfter=after,stable=size==after==count))
            except Exception as failure:errors.append(dict(remote=remote,error=type(failure).__name__))
        probe='/data/ps4java/gpu-probe';ftp.cwd(probe)
        names=[n.rsplit('/',1)[-1] for n in ftp.nlst()];groups={}
        for name in names:
            match=re.fullmatch(r'v227-([0-9]{10,20})-([A-Za-z0-9_.-]{1,96})',name)
            if match and not re.search(r'account|token|vault|session-key',match[2],re.I):groups.setdefault(int(match[1]),[]).append(name)
        for run in sorted(groups,reverse=True)[:6]:
            for name in groups[run]:receive(probe+'/'+name,str(run)+'/'+name)
        base='/data/ps4java/launcher/v1';ftp.cwd(base)
        available={n.rsplit('/',1)[-1] for n in ftp.nlst()}
        for name in ['service-bootstrap-2.27.log','lifecycle.jsonl','usb-native-2.51.jsonl']:
            if name in available:receive(base+'/'+name,'frontend/'+name)
        # Separate-process C2 evidence; no account stores or arbitrary files.
        tests=base+'/runtime-tests'
        try:ftp.cwd(tests);testNames=[n.rsplit('/',1)[-1]for n in ftp.nlst()]
        except Exception:testNames=[]
        allowed=re.compile(r'c2-251-([0-9]{1,20})(?:\.jsonl|-(?:java|native|vm|hs-error)\.log(?:\.[0-2](?:\.current)?)?)')
        ids=sorted({int(m[1])for n in testNames if(m:=allowed.fullmatch(n))},reverse=True)[:8]
        for name in sorted(testNames):
            match=allowed.fullmatch(name)
            if match and int(match[1])in ids:receive(tests+'/'+name,'runtime-c2/'+name)
    result=dict(schema=1,readOnly=True,endpoint=args.host+':'+str(args.port),files=rows,errors=errors,
                rawLogsOutsideGit=True,accountFilesExcluded=True,worldsUntouched=True,physicalPassInferred=False)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    report('alilauncher-dev251-console-collection-v1.json',result)

if __name__=='__main__':main()
