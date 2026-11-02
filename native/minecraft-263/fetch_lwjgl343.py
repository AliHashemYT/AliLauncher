"""Pin official LWJGL3.4.3 source and open-source Java artifacts, no game JAR."""
from common import *
import urllib.request,urllib.error,ssl,tarfile
target_path=ROOT/'artifacts/minecraft263-target-v1.json';target=json.loads(target_path.read_text(encoding='utf8'))
assert target['lwjgl']=='3.4.3';out=output('lwjgl343-source');agent={'User-Agent':'AliLauncher-native-port/0.1 (by AliHashemYT)'};transfers=[]
def read(url,limit):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=agent),timeout=30) as r:
            data=r.read(limit+1)
            if len(data)>limit:raise ValueError('Download bound exceeded')
            return data
    except urllib.error.URLError as e:
        if not isinstance(e.reason,ssl.SSLCertVerificationError):raise
        # Python's CA set may miss the issuer present in the Windows trust store.
        # Windows curl uses Schannel validation. Never use --insecure/-k or a
        # disabled-verification SSL context; host/content hashes remain required.
        p=out/('https-'+str(len(transfers))+'.body')
        command=['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https',
            '--max-time','60','--max-filesize',str(limit),'--user-agent',agent['User-Agent'],'--output',str(p),url]
        r=subprocess.run(command,capture_output=True,text=True,timeout=65)
        transfers.append(dict(command=command,exitCode=r.returncode,diagnostic=r.stderr[:2000]))
        assert not r.returncode,'Verified Schannel download failed: '+r.stderr[:1000]
        data=p.read_bytes();assert len(data)<=limit;return data
ref_url='https://api.github.com/repos/LWJGL/lwjgl3/git/ref/tags/3.4.3'
ref=json.loads(read(ref_url,16384));item=ref['object'];tag_chain=[ref]
for _ in range(3):
    if item['type']=='commit':break
    assert item['type']=='tag' and item['url'].startswith('https://api.github.com/repos/LWJGL/lwjgl3/git/tags/')
    row=json.loads(read(item['url'],32768));tag_chain.append(row);item=row['object']
assert item['type']=='commit';commit=item['sha'];assert len(commit)==40
archive=ROOT/'.deps/lwjgl3-3.4.3-src.tar.gz';url='https://codeload.github.com/LWJGL/lwjgl3/tar.gz/'+commit
if not archive.exists():
    temporary=archive.with_suffix('.gz.downloading');assert not temporary.exists()
    temporary.write_bytes(read(url,100*1024*1024));temporary.rename(archive)
dest=Path('G:/OrbisCraft-Builds/sources/lwjgl3-3.4.3')
if not dest.exists():
    dest.mkdir(parents=True);total=0
    with tarfile.open(archive,'r:gz') as tar:
        for n,m in enumerate(tar):
            assert n<40000 and not m.issym() and not m.islnk(),'Unsafe source archive entry'
            parts=Path(m.name).parts[1:]
            if not parts:continue
            assert not any(p in ['..','.'] or ':' in p or '\\' in p for p in parts)
            total+=m.size;assert total<512*1024*1024
            m.name='/'.join(parts);tar.extract(m,dest,filter='data')
jars=ROOT/'.deps/lwjgl3-3.4.3-java';jars.mkdir(exist_ok=True);downloads=[]
for row in [*target['javaLibraries'],*target['nativeIntegrations']]:
    parts=row['coordinate'].split(':')
    if parts[0]!='org.lwjgl' or len(parts)!=3:continue
    assert parts[2]=='3.4.3';a=row['officialArtifact'];assert a['url'].startswith('https://libraries.minecraft.net/org/lwjgl/')
    p=jars/Path(a['path']).name
    if not p.exists():
        data=read(a['url'],a['size']);assert len(data)==a['size'] and hashlib.sha1(data).hexdigest()==a['sha1']
        temporary=p.with_suffix('.jar.downloading');assert not temporary.exists();temporary.write_bytes(data);temporary.rename(p)
    data=p.read_bytes();assert len(data)==a['size'] and hashlib.sha1(data).hexdigest()==a['sha1']
    downloads.append(dict(coordinate=row['coordinate'],officialArtifact=a,local=bind(p)));print(parts[1],len(data),flush=True)
assert any(x['coordinate']=='org.lwjgl:lwjgl-sdl:3.4.3' for x in downloads)
license_path=dest/'LICENSE.md';assert license_path.is_file()
data=dict(schema=1,status='official_LWJGL343_source_and_open_source_java_artifacts_pinned',
    repository='https://github.com/LWJGL/lwjgl3',tag='3.4.3',commit=commit,tagEvidence=tag_chain,archiveUrl=url,archive=bind(archive),
    sourceDirectory=str(dest),license=bind(license_path),javaArtifacts=downloads,officialMetadata=bind(target_path),
    transfers=transfers,minecraftGameDownloaded=False,desktopNativeArtifactsDownloaded=False,ps4OperationVerified=False)
lock=HERE/'lwjgl343-source.lock.json'
if lock.exists():
    prior=json.loads(lock.read_text(encoding='utf8'));assert prior['commit']==commit and prior['archive']==data['archive']
else:lock.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
report('lwjgl343-source-v1.json',data)
