"""Read only the delivered 1.64 isolated profile; preserve full stable bytes."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib, importlib.util, json

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('world_check',ROOT/'native/pregen-world-v1/world_check_v2.py')
world=importlib.util.module_from_spec(spec);spec.loader.exec_module(world)

def main():
    delivery=ROOT/'artifacts/minecraft-pregen-world-delivery-v1.json'
    d=json.loads(delivery.read_text(encoding='utf-8'))
    remote=d['remoteRoot']
    assert remote=='/data/ps4java/performance-worlds/pregen-20261021t173123966252z'
    out=Path('D:/PS4-Java-Builds/world164-postrun')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    records=[];lists={}
    with FTP(timeout=30) as ftp:
        ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I')
        def fetch(name):
            data=bytearray()
            def block(b):
                data.extend(b)
                if len(data)>32*1024*1024: raise ValueError('Read bound exceeded')
            ftp.retrbinary('RETR '+name,block,65536)
            return bytes(data)
        names=[r['remote'] for r in d['files']]+[remote+'/game/saves/Demo_World/session.lock']
        for name in names:
            rel=str(PurePosixPath(name).relative_to(remote))
            target=out/rel;target.parent.mkdir(parents=True,exist_ok=True)
            try:
                a=fetch(name);b=fetch(name)
            except error_perm as e:
                records.append(dict(remote=name,error=str(e)));continue
            assert a==b,'Profile changing during collection: '+name
            target.write_bytes(a)
            old=next((r for r in d['files'] if r['remote']==name),None)
            rec=dict(remote=name,relative=rel,local=world.binding(target),stableDoubleRead=True)
            rec['sameAsDelivered']=bool(old and rec['local']['sha256']==old['sha256'] and len(a)==old['bytes'])
            records.append(rec)
        for suffix in ('','/game','/game/saves','/game/saves/Demo_World','/game/saves/Demo_World/region'):
            rows=[];ftp.retrlines('LIST '+remote+suffix,rows.append);lists[remote+suffix]=rows
    valid=world.inspect_world(out/'game/saves/Demo_World')
    r=dict(schema=1,status='read_only_stable_post164_profile_collected',sourceDelivery=world.binding(delivery),collector=world.binding(__file__),endpoint='192.168.1.18:2121',records=records,listings=lists,worldContainer=valid,worldEnteredOnPs4=False,writePermissionTested=False,lockPresenceIsNotProofOfActiveLock=True,scope='Full bytes and readable paths verified; no save, permissions, locks or console settings changed. Container validity and a session.lock do not prove completed world loading.')
    path=out/'report.json';path.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(path),unchanged=sum(x.get('sameAsDelivered',False) for x in records),files=len(records),fullChunks=valid['fullOverworldChunks'])))

if __name__=='__main__':main()
