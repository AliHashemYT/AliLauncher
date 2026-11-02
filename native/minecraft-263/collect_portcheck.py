"""Bounded, read-only FTP collection. Never reads worlds/accounts/vaults."""
from common import *
from ftplib import FTP
import re
out=output('minecraft263-console');files=[];errors=[]
with FTP(timeout=20) as f:
    f.connect('192.168.1.15',2121);f.login();f.voidcmd('TYPE I')
    names=f.nlst('/data/ps4java/port263')
    for value in sorted(names):
        name=value.rsplit('/',1)[-1]
        if not re.fullmatch(r'(p263-[0-9]+-(trace.jsonl|summary.json|fault.json|driver.log|capabilities.json)|sdl-[0-9]+-(trace.jsonl|summary.json|fault.json|stack.jsonl|driver.log|error.log)|j25-[0-9]+-(trace.jsonl|summary.json|timeout.json|vm.log|java.log|hs-error.log|fault.jsonl|startup.log(?:\.[01])?))',name):continue
        remote='/data/ps4java/port263/'+name
        try:
            size=f.size(remote)
            if size is None or size>4*1024*1024:raise ValueError('Log bounds')
            data=bytearray()
            def consume(chunk):
                if len(data)+len(chunk)>4*1024*1024:raise ValueError('Growing log exceeds bound')
                data.extend(chunk)
            f.retrbinary('RETR '+remote,consume)
            stable=f.size(remote)==size==len(data)
            p=out/name;p.write_bytes(data);files.append(dict(remote=remote,local=bind(p),stable=stable))
        except Exception as e:errors.append(dict(remote=remote,error=str(e)))
report('minecraft263-console-collection-latest.json',dict(schema=1,readOnly=True,outputDirectory=str(out),
    credentialStorageExcluded=True,files=files,errors=errors))
(out/'receipt.json').write_text(json.dumps(dict(readOnly=True,files=files,errors=errors),indent=2)+'\n',encoding='utf8')
