#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Reproduce the stable public CA-only JKS without a developer drive, a local JDK
trust store, private certificates, or disabling certificate/hostname validation.
"""
from pathlib import Path
import argparse, base64, hashlib, json, re, struct
ROOT=Path(__file__).resolve().parents[1]
def utf(value):
    encoded=value.encode('ascii');return struct.pack('>H',len(encoded))+encoded
def build(raw,pin):
    if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('Pinned public CA source checksum mismatch')
    blocks=re.findall(rb'-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----',raw,re.S)
    certs=[base64.b64decode(re.sub(rb'\s',b'',value),validate=True) for value in blocks]
    if len(certs)!=118 or len(set(certs))!=118:raise ValueError('Pinned public CA root set differs')
    data=struct.pack('>III',0xfeedfeed,2,len(certs))
    for der in sorted(certs,key=lambda b:hashlib.sha256(b).hexdigest()):
        alias='mozilla-'+hashlib.sha256(der).hexdigest()
        data+=struct.pack('>I',2)+utf(alias)+struct.pack('>q',0)+utf('X.509')+struct.pack('>I',len(der))+der
    # JKS integrity password is the standard public trust-store password, not an account secret.
    return data+hashlib.sha1('changeit'.encode('utf-16be')+b'Mighty Aphrodite'+data).digest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pem',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    row=next(r for r in json.loads((ROOT/'release/dependencies.lock.json').read_text(encoding='utf8'))['downloads'] if r['id']=='mozilla-ca')
    data=build(a.pem.read_bytes(),row['sha256']);a.output.parent.mkdir(parents=True,exist_ok=True)
    # Never replace a prior candidate's trust store.
    with a.output.open('xb')as file:file.write(data)
    print(json.dumps({'roots':118,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'privateKeys':False,'tlsValidationDisabled':False}))
if __name__=='__main__':main()
