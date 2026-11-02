"""Pinned Mozilla server-auth root program export; no host/user certificates or private keys."""
from pathlib import Path
import base64,hashlib,json,re,struct
ROOT=Path(__file__).resolve().parents[3]
OUT=Path('H:/PS4-Java-Builds/launcher-trust-1.87')
PIN='796f1389bfea13c0ed78f663b765baaff54a508e5483786bd6ece73c5e3e3cbe'
def utf(text):
 b=text.encode('ascii');return struct.pack('>H',len(b))+b
def main():
 pem=OUT/'mozilla-2026-10-20.pem';raw=pem.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
 certs=[base64.b64decode(re.sub(rb'\s',b'',value),validate=True)for value in re.findall(rb'-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----',raw,re.S)]
 assert len(certs)==118 and len(set(certs))==118
 data=struct.pack('>III',0xfeedfeed,2,len(certs));inventory=[]
 for der in sorted(certs,key=lambda b:hashlib.sha256(b).hexdigest()):
  digest=hashlib.sha256(der).hexdigest();alias='mozilla-'+digest
  data+=struct.pack('>I',2)+utf(alias)+struct.pack('>q',0)+utf('X.509')+struct.pack('>I',len(der))+der
  inventory.append(dict(alias=alias,sha256=digest,bytes=len(der)))
 data+=hashlib.sha1('changeit'.encode('utf-16be')+b'Mighty Aphrodite'+data).digest()
 target=OUT/'cacerts';target.write_bytes(data)
 report=dict(schema=1,source='https://curl.se/ca/cacert-2026-10-20.pem',sourceSha256=PIN,license='MPL-2.0',roots=inventory,store=dict(path=str(target),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()),privateKeys=False,hostTrustStoreCopied=False,certificateValidationDisabled=False,consoleVerified=False,scope='Public Mozilla TLS root export. Standard Java PKIX and HTTPS hostname validation remain mandatory; this is not Firefox-specific policy enforcement.')
 (ROOT/'artifacts/launcher-trust-1.87-v1.json').write_text(json.dumps(report,indent=2)+'\n');print(target)
if __name__=='__main__':main()
