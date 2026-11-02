"""Verify every inherited C1 archive member, not just its name."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def members(path):
 rows=[];names=b''
 with Path(path).open('rb') as f:
  assert f.read(8)==b'!<arch>\n'
  while True:
   header=f.read(60)
   if not header:break
   assert len(header)==60 and header[-2:]==b'`\n'
   raw=header[:16].decode('ascii').strip();size=int(header[48:58]);data=f.read(size);assert len(data)==size
   if size%2:assert len(f.read(1))==1
   if raw=='//':names=data;continue
   if raw in ['/','/SYM64/']:continue
   if raw.startswith('#1/'):
    n=int(raw[3:]);name=data[:n].decode('utf-8').rstrip('\0');data=data[n:]
   elif raw.startswith('/'):
    index=int(raw[1:]);end=names.index(b'/\n',index);name=names[index:end].decode('utf-8')
   else:name=raw.rstrip('/')
   rows.append(dict(name=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 assert len({r['name'] for r in rows})==len(rows);return rows
sessionPath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json';session=json.loads(sessionPath.read_text(encoding='utf-8'));priorPath=ROOT/'artifacts/hotspot-c1-orbis-link-v7.json';prior=json.loads(priorPath.read_text(encoding='utf-8'))
assert bind(prior['archive']['path'])==prior['archive'] and bind(session['archive']['path'])==session['archive']
a=members(prior['archive']['path']);b=members(session['archive']['path']);assert [x['name'] for x in a]==[x['name'] for x in b]
changed=[dict(before=x,after=y) for x,y in zip(a,b) if x!=y];assert len(changed)==1 and changed[0]['after']['name']=='zero-hotspot-primitives.o'
target=ROOT/'artifacts/c1-archive-preservation-1.66-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='all_C1_archive_members_verified_exactly_one_policy_unit_changed',session=bind(sessionPath),prior=bind(priorPath),oldArchive=prior['archive'],newArchive=session['archive'],unchangedMembers=len(a)-1,changed=changed,memberRows=b,zeroGameVmModified=False),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),unchanged=len(a)-1,changed=len(changed))))
