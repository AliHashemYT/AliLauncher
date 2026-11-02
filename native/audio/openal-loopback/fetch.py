"""Retrieve the exact pinned public archive; no version discovery or source patching."""
import hashlib, io, json, tarfile
from pathlib import Path
from urllib.request import Request, urlopen
HERE=Path(__file__).parent
lock=json.loads((HERE/'sources.lock.json').read_text())
archive=Path(lock['archive']);source=Path(lock['source'])
if archive.exists():data=archive.read_bytes()
else:
    data=urlopen(Request(lock['url'],headers={'User-Agent':'PS4JavaResearch/0.1'}),timeout=60).read()
if hashlib.sha256(data).hexdigest()!=lock['sha256']:raise ValueError('Pinned archive SHA-256 mismatch')
archive.parent.mkdir(parents=True,exist_ok=True)
if not archive.exists():archive.write_bytes(data)
source.mkdir(parents=True,exist_ok=True)
count=0
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
    for member in tar.getmembers():
        parts=Path(member.name).parts[1:]
        if not parts:continue
        target=(source/Path(*parts)).resolve()
        if not target.is_relative_to(source.resolve()) or member.issym() or member.islnk():raise ValueError('Archive path escape/link')
        if member.isdir():target.mkdir(parents=True,exist_ok=True)
        elif member.isfile():
            content=tar.extractfile(member).read();target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                if target.read_bytes()!=content:raise ValueError('Preserving changed source: '+str(target))
            else:target.write_bytes(content)
            count+=1
        else:raise ValueError('Unsupported source archive entry')
print(json.dumps({'status':'pinned_source_verified','revision':lock['revision'],'files':count,'sha256':lock['sha256']}))
