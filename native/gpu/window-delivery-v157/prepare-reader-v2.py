"""Preserve the first reader; allow bounded full-game class logs up to64MiB."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).parent;ROOT=HERE.parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=HERE/'record-v2.py';assert not target.exists()
 old=HERE/'record.py';text=old.read_text()
 a="assert binding(delivery['packageReport']['path'])==delivery['packageReport'] and binding(delivery['receiver']['path'])==delivery['receiver']==binding(Path(__file__).with_name('record.py'))"
 assert text.count(a)==1
 text=text.replace(a,a+"\n    # The new reader is separately bound; the delivered original remains immutable.\n    assert binding(Path(__file__).with_name('record.py'))==delivery['receiver']")
 a="size=ftp.size(name);assert type(size) is int and 0<=size<=CAP"
 assert text.count(a)==1
 text=text.replace(a,"size=ftp.size(name);limit=64*1024*1024 if class_pattern.fullmatch(name) else CAP;assert type(size) is int and 0<=size<=limit, (name,size,limit)")
 target.write_text(text,encoding='utf-8')
 p=ROOT/'artifacts/minecraft-console-reader-1.57-v2.json';assert not p.exists()
 p.write_text(json.dumps(dict(schema=1,status='bounded_class_log_reader_revision',original=binding(old),reader=binding(target),preparation=binding(__file__),classLogMaximumBytes=67108864,otherFileMaximumBytes=8388608,reason='Original reader stopped after preserving both run summaries because real class logs are10966319 and10965908bytes. No console output or acceptance policy changed.'),indent=2)+'\n')
 print(str(target))
if __name__=='__main__':main()
