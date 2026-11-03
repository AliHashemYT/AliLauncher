"""AliLauncher by AliHashemYT. Single FTP session with complete readback."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game/deliver.py'
text=source.read_text(encoding='utf8').replace('dev235','dev237').replace('2.35','2.37')
# Progress markers contain byte counts only, never FTP/account credentials.
text=text.replace("with pkg.open('rb') as stream:f.storbinary('STOR '+temporary,stream,1024*1024)","with pkg.open('rb') as stream:\n            uploaded=0;nextUpload=128*1024*1024\n            def sent(b):\n                nonlocal uploaded,nextUpload\n                uploaded+=len(b)\n                if uploaded>=nextUpload:print('FTP upload bytes',uploaded,flush=True);nextUpload+=128*1024*1024\n            f.storbinary('STOR '+temporary,stream,1024*1024,sent)")
text=text.replace("f.rename(temporary,remote);h=hashlib.sha256();total=0","f.rename(temporary,remote);print('FTP upload complete; full readback begins',flush=True);h=hashlib.sha256();total=0;nextRead=128*1024*1024")
text=text.replace('nonlocal total','nonlocal total,nextRead').replace('total+=len(b);h.update(b)','total+=len(b);h.update(b)\n            if total>=nextRead:print("FTP readback bytes",total,flush=True);nextRead+=128*1024*1024')
exec(compile(text,str(source)+'-derived237','exec'))
