"""AliLauncher by AliHashemYT. Read-only Java25 logs for the delivered 2.60.

Run after the frontend/C2 collector, never concurrently: one FTP session at
a time. No account stores or worlds are retrieved; raw logs remain outside Git.
"""
from pathlib import Path
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--host',default='192.168.1.38');parser.add_argument('--port',type=int,default=2121);args=parser.parse_args()
    receipt=ROOT/'artifacts/alilauncher-dev260-package-v1.json';package=json.loads(receipt.read_text())
    metadata=Path(package['outputDirectory'])/'package/alilauncher-build.json'
    expected=next(r['sha256']for r in package['payloads']if r['target']=='alilauncher-build.json')
    assert hashlib.sha256(metadata.read_bytes()).hexdigest()==expected
    buildId=json.loads(metadata.read_text())['game263BuildId']
    source=ROOT/'native/minecraft-263/game/collect.py';text=source.read_text(encoding='utf8')
    old="deliveryPath=ROOT/'artifacts/alilauncher-dev235-delivery-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf8'));expected=delivery['gameBuildId'];out=output('minecraft263-game-console')"
    new="deliveryPath=ROOT/'artifacts/alilauncher-dev260-package-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf8'));expected="+repr(buildId)+";out=output('minecraft263-game260-console')"
    assert text.count(old)==1;text=text.replace(old,new)
    # Do not select only the largest eight process-time counters: those can
    # wrap. Scan the bounded trace set and correlate actual build identities.
    assert text.count('reverse=True)[:8]')==1;text=text.replace('reverse=True)[:8]','reverse=True)[:128]')
    assert text.count("f.connect('192.168.1.15',2121)")==1
    text=text.replace("f.connect('192.168.1.15',2121)",'f.connect('+repr(args.host)+','+str(args.port)+')')
    text=text.replace('minecraft263-game-console-collection-v1.json','minecraft263-game260-console-collection-v1.json')
    exec(compile(text,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
if __name__=='__main__':main()
