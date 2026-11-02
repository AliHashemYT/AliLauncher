"""Reproduce pinned public source/host-tool downloads without editing Java17."""
from common import *
import urllib.request,tarfile,zipfile
lock=json.loads((HERE/'source.lock.json').read_text(encoding='utf8'))
for row in [*lock['sources'],lock['hostJdk']]:
    archive=ROOT/row['archive']
    if not archive.exists():
        url=row.get('archiveUrl',row.get('url'));temporary=archive.with_suffix(archive.suffix+'.downloading')
        assert not temporary.exists(),'Preserve incomplete download for review'
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AliLauncher source bootstrap'}),timeout=60) as r,temporary.open('wb') as f:
            count=0
            while chunk:=r.read(1024*1024):
                count+=len(chunk)
                if count>row['bytes']:raise ValueError('Oversized archive')
                f.write(chunk)
        b=bind(temporary);assert b['bytes']==row['bytes'] and b['sha256']==row['sha256'];temporary.rename(archive)
    b=bind(archive);assert b['bytes']==row['bytes'] and b['sha256']==row['sha256'],str(archive)
    if 'directory' in row:
        dest=ROOT/row['directory']
        if not dest.exists():
            dest.mkdir()
            with tarfile.open(archive) as t:
                for m in t:
                    parts=Path(m.name).parts[1:]
                    if not parts:continue
                    m.name='/'.join(parts);t.extract(m,dest,filter='data')
    elif not (ROOT/'.deps/jdk25-host/jdk-25.0.1+8').exists():
        dest=ROOT/'.deps/jdk25-host';dest.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                path=Path(member.filename)
                if path.is_absolute() or '..' in path.parts or ':' in member.filename:raise ValueError('Unsafe archive path')
                z.extract(member,dest)
for row in lock['criticalFiles']:
    actual=bind(ROOT/row['path']);assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256'],row['path']
target=Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14')
if not target.exists():
    import shutil
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(SDL,target)
verify_sources()
print('Pinned Java25 and SDL sources and host JDK verified; no Java17 files changed')
