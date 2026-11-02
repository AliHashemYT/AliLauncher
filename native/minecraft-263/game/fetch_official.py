"""AliLauncher by AliHashemYT: verified private developer content preparation.

Downloads authentic26.3 files outside Git/PKGs after a recorded real PS4
entitlement stage. This receipt is provenance, NOT a replacement launch token:
the real console launch must still consume its authenticated account handoff.
No credentials, account stores, worlds or previous game versions are read.
"""
import argparse,concurrent.futures,hashlib,json,os,shutil,sys,time,urllib.request,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,bind,output,report
HOSTS={'piston-meta.mojang.com','piston-data.mojang.com','libraries.minecraft.net','resources.download.minecraft.net','launcher.mojang.com'}
def valid(p,sha,size):
    if p.is_symlink() or not p.is_file() or p.stat().st_size!=size:return False
    with p.open('rb') as f:return hashlib.file_digest(f,'sha1').hexdigest()==sha
def fetch(row,path):
    sha=row['sha1'];size=row['size'];url=row['url'];u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or u.hostname not in HOSTS or u.username or u.password or u.port not in [None,443] or not isinstance(size,int) or size<0 or size>128*1024*1024 or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Official download descriptor rejected')
    path.parent.mkdir(parents=True,exist_ok=True)
    if valid(path,sha,size):return dict(reused=True,file=bind(path))
    pending=path.with_name(path.name+'.partial')
    if pending.is_symlink():raise ValueError('Unsafe partial download')
    # A completed partial is promoted only after full size/hash verification.
    if valid(pending,sha,size):os.replace(pending,path);return dict(reused=True,file=bind(path))
    offset=pending.stat().st_size if pending.is_file() else 0
    if offset>size:offset=0
    headers={'User-Agent':'AliLauncher/26.3 private development by AliHashemYT','Accept-Encoding':'identity'}
    if offset:headers['Range']='bytes='+str(offset)+'-'
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as response:
        dest=urllib.parse.urlsplit(response.url)
        if dest.scheme!='https' or dest.hostname not in HOSTS:raise ValueError('Unapproved redirect')
        if offset and response.status==206:
            if not response.headers.get('Content-Range','').startswith('bytes '+str(offset)+'-'):raise ValueError('Incorrect range response')
        else:offset=0
        total=offset
        with pending.open('ab' if offset else 'wb') as f:
            while True:
                block=response.read(256*1024)
                if not block:break
                total+=len(block)
                if total>size:raise ValueError('Oversized official download')
                f.write(block)
            f.flush();os.fsync(f.fileno())
    if not valid(pending,sha,size):raise ValueError('Official download size/SHA1 mismatch; existing installation preserved')
    os.replace(pending,path);return dict(reused=False,file=bind(path))
def safe(root,relative):
    p=Path(relative)
    if not relative or '\\' in relative or ':' in relative or p.is_absolute() or any(x in ['.','..',''] for x in relative.split('/')):raise ValueError('Unsafe official library path')
    result=root/p
    if not result.resolve().is_relative_to(root.resolve()):raise ValueError('Library escaped private cache')
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument('--ownership-evidence',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--assets',action='store_true');a=p.parse_args()
    evidence=json.loads(a.ownership_evidence.read_text(encoding='utf8'))
    if not evidence.get('readOnly') or not any(x.get('stage')=='java_ownership_and_profile_verified' for x in evidence.get('timeCorrelatedAuthStages',[])):raise ValueError('Verified PS4 entitlement-stage evidence required')
    target=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'));metaPath=Path(target['rawMetadata']['path']);assert bind(metaPath)==target['rawMetadata']
    m=json.loads(metaPath.read_text(encoding='utf8'));assert m['id']=='26.3' and m['javaVersion']['majorVersion']==25
    folder=a.directory.resolve();folder.mkdir(parents=True,exist_ok=True);rows=[];classpath=[]
    client=folder/'versions/26.3/client.jar';rows.append(dict(kind='client',**fetch(m['downloads']['client'],client)));classpath.append(str(client))
    libraryRows=[]
    for x in m['libraries']:
        name=x['name'];artifact=x.get('downloads',{}).get('artifact')
        if not artifact:continue
        # Shared JVM libraries only; desktop JNI classifiers are NOT Orbis code.
        parts=name.split(':')
        if len(parts)>3:continue
        if name.startswith('ca.weblite:'):continue
        targetPath=safe(folder/'libraries',artifact['path']);libraryRows.append((name,artifact,targetPath))
    def get(row):
        name,descriptor,path=row;return dict(kind='library',coordinate=name,**fetch(descriptor,path))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(get,libraryRows):rows.append(row);classpath.append(row['file']['path'])
    print('AUTHENTIC_CLIENT_AND_LIBRARIES',len(libraryRows),flush=True)
    index=folder/'assets/indexes/34.json';rows.append(dict(kind='asset-index',**fetch(m['assetIndex'],index)))
    assets=json.loads(index.read_text(encoding='utf8'))['objects'];unique={x['hash']:x['size'] for x in assets.values()}
    if a.assets:
        def asset(row):
            sha,size=row;relative=sha[:2]+'/'+sha
            return dict(kind='asset',**fetch(dict(url='https://resources.download.minecraft.net/'+relative,sha1=sha,size=size),folder/'assets/objects'/relative))
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for n,row in enumerate(pool.map(asset,sorted(unique.items())),1):
                rows.append(row)
                if n%200==0:print('VERIFIED_ASSETS',n,'/',len(unique),flush=True)
    receipt=dict(schema=1,status='official_private_content_verified',version='26.3',creator='AliHashemYT',mainClass=m['mainClass'],javaFeature=25,metadata=target['rawMetadata'],ownershipEvidence=bind(a.ownership_evidence),directory=str(folder),classpath=classpath,files=rows,assetsExpected=len(unique),assetsFetched=a.assets,desktopNativesUsedForOrbis=False,launchAuthenticationStillRequired=True,proprietaryFilesInGitOrPkg=False,worldsReadOrModified=False,minecraftExecuted=False)
    (folder/'content-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8',newline='\n');report('minecraft263-content-v1.json',receipt)
if __name__=='__main__':main()
