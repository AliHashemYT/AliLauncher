"""Pin the real libffi3.8 API required by LWJGL3.4.3, preserve stable3.4.8."""
from common import *
import tarfile
out=output('libffi38-source');transfers=[]
def fetch(url,limit):
    p=out/('download-'+str(len(transfers)));c=['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https',
        '--max-time','45','--max-filesize',str(limit),'--user-agent','AliLauncher-native-port/0.1','--output',str(p),url]
    r=run(c,out,'https-'+str(len(transfers)),50);transfers.append(r);assert not r['exitCode'],r['log']['path']
    data=p.read_bytes();assert len(data)<=limit;return data
ref=json.loads(fetch('https://api.github.com/repos/libffi/libffi/git/ref/tags/v3.8.0',16384));item=ref['object'];chain=[ref]
for _ in range(3):
    if item['type']=='commit':break
    assert item['type']=='tag' and item['url'].startswith('https://api.github.com/repos/libffi/libffi/git/tags/')
    row=json.loads(fetch(item['url'],32768));chain.append(row);item=row['object']
assert item['type']=='commit';commit=item['sha'];archive=ROOT/'.deps/libffi-3.8.0-src.tar.gz'
url='https://codeload.github.com/libffi/libffi/tar.gz/'+commit
if not archive.exists():archive.write_bytes(fetch(url,16*1024*1024))
dest=Path('G:/OrbisCraft-Builds/sources/libffi-3.8.0')
if not dest.exists():
    dest.mkdir(parents=True)
    with tarfile.open(archive,'r:gz') as t:
        total=0
        for n,m in enumerate(t):
            assert n<20000 and not m.issym() and not m.islnk()
            parts=Path(m.name).parts[1:]
            if not parts:continue
            assert not any(p in ['..','.'] or ':' in p or '\\' in p for p in parts)
            total+=m.size;assert total<128*1024*1024
            m.name='/'.join(parts);t.extract(m,dest,filter='data')
assert (dest/'src/x86/ffi64.c').is_file()
data=dict(schema=1,repository='https://github.com/libffi/libffi',tag='v3.8.0',commit=commit,tagEvidence=chain,archiveUrl=url,
    archive=bind(archive),sourceDirectory=str(dest),license=bind(dest/'LICENSE'),transfers=transfers,stableLibffiChanged=False)
p=HERE/'libffi38-source.lock.json'
if p.exists():
    old=json.loads(p.read_text(encoding='utf8'));assert old['commit']==commit and old['archive']==data['archive']
else:p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
report('libffi38-source-v1.json',data)
