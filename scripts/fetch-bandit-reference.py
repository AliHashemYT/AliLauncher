"""Keep a pinned private Bandit reference and its license outside project source."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
REPO='veroxsity/JavaUWP'
def fetch(url):
    request=urllib.request.Request(url,headers={'User-Agent':'PS4Java-private-research','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request,timeout=30) as response: return response.read()
def main():
    commit=json.loads(fetch('https://api.github.com/repos/'+REPO+'/commits/main'))['sha']
    tree=json.loads(fetch('https://api.github.com/repos/'+REPO+'/git/trees/'+commit+'?recursive=1'))
    if tree.get('truncated'):raise ValueError('Incomplete upstream tree')
    selected={'LICENSE','README.md','docs/ARCHITECTURE.md','MC.Xbox/launch/loaders/fabric.cpp',
        'MC.Xbox/launch/runtime_manager.cpp','MC.Xbox/launch/minecraft_launch.cpp'}
    # Review filesystem compatibility implementations where present.
    for row in tree['tree']:
        if row['type']=='blob' and row['path'].startswith('compat_mod/') and any(
            name in row['path'].lower() for name in ('unixfilesystem','unixnativedispatcher','files.java')):
            selected.add(row['path'])
    blobs={row['path']:row['sha'] for row in tree['tree'] if row['type']=='blob'}
    if not {'LICENSE','README.md','docs/ARCHITECTURE.md'}<=blobs.keys():raise ValueError('Missing upstream notices')
    out=Path('D:/PS4-Java-Builds/bandit-private-reference')/commit
    rows=[]
    for relative in sorted(selected & blobs.keys()):
        url='https://raw.githubusercontent.com/'+REPO+'/'+commit+'/'+relative
        data=fetch(url)
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if blob!=blobs[relative]:raise ValueError('Upstream blob mismatch: '+relative)
        path=out/relative;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes()!=data:raise ValueError('Private snapshot differs')
        path.write_bytes(data)
        rows.append({'upstreamPath':relative,'url':url,'path':str(path),'gitBlob':blob,
            'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
    report={'schema':1,'repository':'https://github.com/'+REPO,'commit':commit,
        'recordedAt':datetime.now(timezone.utc).isoformat(),'attribution':'veroxsity / BanditVault',
        'license':'MinecraftJavaUWP Custom Use License','privateReferenceOnly':True,
        'upstreamCodeImportedIntoLauncher':False,'files':rows}
    report_path=out/'reference.json';report_path.write_text(json.dumps(report,indent=2)+'\n')
    (ROOT/'artifacts/bandit-private-reference.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'commit':commit,'files':len(rows),'privateDirectory':str(out),'codeImported':False}))
if __name__=='__main__':main()
